"""App, Runner e sessões persistidas; operações de conversa usadas pela API.

- O `user_id` do ADK é o número do apartamento; o `session_id` é gerado aqui.
- O apartamento entra no state da sessão na criação (`state={"apartamento": ...}`)
  e é registrado na tabela `sessoes` do condomínio, de onde a API o recupera.
- Pendências de confirmação são calculadas a partir dos eventos persistidos,
  sem nenhum estado em memória, então sobrevivem ao reinício (Garantia 3).
"""

import asyncio
import logging
import uuid

import httpx
from google.adk.apps import App
from google.adk.runners import Runner
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import errors as erros_genai
from google.genai import types

from aurora import config, repositorio
from aurora.agentes import recepcao
from aurora.ferramentas import resolver_area
from aurora.sessao import CHAVE_APARTAMENTO

log = logging.getLogger("aurora.execucao")

NOME_APP = "aurora"
CONFIRMACAO = "adk_request_confirmation"


class SessaoInexistente(Exception):
    """A sessão não está registrada no condomínio."""


class ModeloIndisponivel(Exception):
    """O modelo falhou (cota, rede ou erro do serviço) mesmo depois das retentativas."""


class FalhaDeRetomada(Exception):
    """A confirmação foi aceita, mas continua pendente depois da execução."""


_servico: SqliteSessionService | None = None
_runner: Runner | None = None
_travas: dict[str, asyncio.Lock] = {}


def iniciar() -> None:
    """Cria o App, o serviço de sessão e o Runner uma única vez."""
    global _servico, _runner
    if _runner is not None:
        return
    config.DIR_ARMAZENAMENTO.mkdir(parents=True, exist_ok=True)
    _servico = SqliteSessionService(str(config.DIR_ARMAZENAMENTO / "sessoes.db"))
    app = App(name=NOME_APP, root_agent=recepcao)
    _runner = Runner(app=app, session_service=_servico)


async def encerrar() -> None:
    global _servico, _runner
    if _runner is not None:
        await _runner.close()
    if _servico is not None:
        await _servico.close()
    _runner = None
    _servico = None
    _travas.clear()


def _trava(session_id: str) -> asyncio.Lock:
    """Uma trava por sessão: mensagens e confirmações da mesma sessão não se cruzam."""
    return _travas.setdefault(session_id, asyncio.Lock())


def _apartamento(session_id: str) -> str:
    apartamento = repositorio.apartamento_da_sessao_registrada(session_id)
    if apartamento is None:
        raise SessaoInexistente(session_id)
    return apartamento


async def _obter_sessao(session_id: str):
    apartamento = _apartamento(session_id)
    sessao = await _servico.get_session(
        app_name=NOME_APP, user_id=apartamento, session_id=session_id
    )
    if sessao is None:
        raise SessaoInexistente(session_id)
    return sessao


# ----------------------------------------------------------------- sessões


async def criar_sessao(apartamento: str) -> str:
    """Cria a sessão do apartamento (já validado) e a registra no condomínio."""
    session_id = uuid.uuid4().hex
    await _servico.create_session(
        app_name=NOME_APP,
        user_id=apartamento,
        session_id=session_id,
        state={CHAVE_APARTAMENTO: apartamento},
    )
    repositorio.registrar_sessao(session_id, apartamento)
    return session_id


# ------------------------------------------------------------ pendências


def _detalhes(original: dict) -> dict:
    """Dados do que será executado, com a área normalizada para id, nome e taxa."""
    args = dict(original.get("args") or {})
    if "area" in args:
        area = resolver_area(str(args["area"]))
        if area is not None:
            args["area"] = area["id"]
            args["area_nome"] = area["nome"]
            args["taxa"] = area["taxa"]
    return args


def pendentes(sessao) -> list[dict]:
    """Confirmações sem resposta do usuário, na ordem em que foram pedidas."""
    pedidas: dict[str, dict] = {}
    for evento in sessao.events:
        if not evento.content or not evento.content.parts:
            continue
        for parte in evento.content.parts:
            chamada = parte.function_call
            if chamada and chamada.name == CONFIRMACAO and chamada.id:
                original = (chamada.args or {}).get("originalFunctionCall") or {}
                pedidas[chamada.id] = {
                    "id": chamada.id,
                    "acao": original.get("name", ""),
                    "detalhes": _detalhes(original),
                }
            resposta = parte.function_response
            if (
                resposta
                and resposta.name == CONFIRMACAO
                and evento.author == "user"
                and resposta.id in pedidas
            ):
                del pedidas[resposta.id]
    return list(pedidas.values())


# --------------------------------------------------------------- conversa


async def _executar(session_id: str, apartamento: str, mensagem: types.Content) -> str:
    textos: list[str] = []
    try:
        async for evento in _runner.run_async(
            user_id=apartamento, session_id=session_id, new_message=mensagem
        ):
            if evento.author == "user" or not evento.content or not evento.content.parts:
                continue
            for parte in evento.content.parts:
                if parte.text and not parte.thought:
                    textos.append(parte.text)
    except (erros_genai.APIError, httpx.HTTPError) as erro:
        log.error("Falha do modelo na sessão %s: %s", session_id, erro)
        raise ModeloIndisponivel(str(erro)) from erro
    return "\n".join(t.strip() for t in textos if t.strip())


async def _resultado(session_id: str, resposta: str) -> dict:
    sessao = await _obter_sessao(session_id)
    return {"resposta": resposta, "confirmacoes_pendentes": pendentes(sessao)}


async def enviar_mensagem(session_id: str, texto: str) -> dict:
    apartamento = _apartamento(session_id)
    async with _trava(session_id):
        mensagem = types.Content(role="user", parts=[types.Part(text=texto)])
        resposta = await _executar(session_id, apartamento, mensagem)
        return await _resultado(session_id, resposta)


async def responder_confirmacao(
    session_id: str, id_confirmacao: str, confirmado: bool
) -> dict | None:
    """Devolve o resultado da execução, ou None se o id não está pendente na sessão."""
    apartamento = _apartamento(session_id)
    async with _trava(session_id):
        sessao = await _obter_sessao(session_id)
        if id_confirmacao not in {p["id"] for p in pendentes(sessao)}:
            return None
        mensagem = types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id=id_confirmacao,
                        name=CONFIRMACAO,
                        response={"confirmed": confirmado},
                    )
                )
            ],
        )
        try:
            resposta = await _executar(session_id, apartamento, mensagem)
        except ModeloIndisponivel:
            resultado = await _resultado(session_id, "")
            if id_confirmacao in {p["id"] for p in resultado["confirmacoes_pendentes"]}:
                raise  # nada foi consumido: o cliente pode repetir a resposta
            # A resposta foi consumida e a tool já rodou; só o texto final do modelo
            # falhou. Devolve o estado real em vez de um 503 que levaria a um 409.
            log.warning("Confirmação %s executada; sem texto final do modelo.", id_confirmacao)
            return resultado
        resultado = await _resultado(session_id, resposta)
        if id_confirmacao in {p["id"] for p in resultado["confirmacoes_pendentes"]}:
            log.error(
                "Confirmação %s aceita na sessão %s, mas continua pendente: "
                "a retomada não chegou ao agente que a pediu.",
                id_confirmacao,
                session_id,
            )
            raise FalhaDeRetomada(id_confirmacao)
        return resultado


async def eventos(session_id: str) -> list[dict]:
    sessao = await _obter_sessao(session_id)
    return [
        e.model_dump(mode="json", by_alias=True, exclude_none=True)
        for e in sessao.events
    ]
