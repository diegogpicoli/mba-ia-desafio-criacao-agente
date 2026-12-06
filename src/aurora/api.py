"""API FastAPI: rotas de conversa (com modelo) e rotas de verificação (sem modelo)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from aurora import execucao, repositorio, restaurar


@asynccontextmanager
async def _ciclo_de_vida(_app: FastAPI):
    restaurar.garantir_base_inicializada()
    execucao.iniciar()
    try:
        yield
    finally:
        await execucao.encerrar()


app = FastAPI(title="Residencial Aurora", lifespan=_ciclo_de_vida)


class NovaSessao(BaseModel):
    apartamento: str


class NovaMensagem(BaseModel):
    texto: str


class RespostaConfirmacao(BaseModel):
    id: str
    confirmado: bool


_MODELO_INDISPONIVEL = HTTPException(
    status_code=503,
    detail="O modelo está indisponível ou sem cota no momento. Tente novamente em instantes.",
)


def _sessao_ou_404(session_id: str) -> None:
    if repositorio.apartamento_da_sessao_registrada(session_id) is None:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")


# ------------------------------------------------------ rotas de conversa


@app.post("/sessoes", status_code=201)
async def criar_sessao(corpo: NovaSessao) -> dict:
    if not repositorio.apartamento_existe(corpo.apartamento):
        raise HTTPException(status_code=422, detail="Apartamento não existe")
    return {"session_id": await execucao.criar_sessao(corpo.apartamento)}


@app.post("/sessoes/{session_id}/mensagens")
async def enviar_mensagem(session_id: str, corpo: NovaMensagem) -> dict:
    _sessao_ou_404(session_id)
    try:
        return await execucao.enviar_mensagem(session_id, corpo.texto)
    except execucao.ModeloIndisponivel:
        raise _MODELO_INDISPONIVEL


@app.post("/sessoes/{session_id}/confirmacoes")
async def responder_confirmacao(session_id: str, corpo: RespostaConfirmacao) -> dict:
    _sessao_ou_404(session_id)
    try:
        resultado = await execucao.responder_confirmacao(
            session_id, corpo.id, corpo.confirmado
        )
    except execucao.ModeloIndisponivel:
        raise _MODELO_INDISPONIVEL
    except execucao.FalhaDeRetomada:
        raise HTTPException(
            status_code=500,
            detail="A confirmação foi aceita, mas não foi retomada pelo agente.",
        )
    if resultado is None:
        raise HTTPException(
            status_code=409, detail="Não há confirmação pendente com esse id nesta sessão"
        )
    return resultado


@app.get("/sessoes/{session_id}/eventos")
async def eventos_da_sessao(session_id: str) -> list[dict]:
    _sessao_ou_404(session_id)
    return await execucao.eventos(session_id)


# ------------------------------------------------- rotas de verificação


@app.get("/apartamentos/{numero}/reservas")
def reservas_do_apartamento(numero: str) -> list[dict]:
    return repositorio.listar_reservas_ativas(numero)


@app.get("/apartamentos/{numero}/visitantes")
def visitantes_do_apartamento(numero: str) -> list[dict]:
    return repositorio.listar_visitantes(numero)
