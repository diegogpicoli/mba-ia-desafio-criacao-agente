"""Tools dos especialistas de reservas e de visitantes.

Regras que valem para todas as tools deste módulo:
- nenhuma recebe o apartamento como parâmetro: ele vem sempre do state da
  sessão (`apartamento_da_sessao`), e o modelo não consegue escolhê-lo (Garantia 2);
- o repositório é síncrono, então cada chamada vai para `asyncio.to_thread`;
- nenhum retorno contém dado de outro apartamento: checar disponibilidade
  devolve só `livre` ou `ocupada`, nunca o dono da reserva;
- a decisão de pedir confirmação é código (`exige_confirmacao_reserva` e
  `require_confirmation=True`), nunca o modelo (Garantia 1).
"""

import asyncio
import re
import unicodedata
from datetime import datetime

from google.adk.tools import FunctionTool, ToolContext

from aurora import repositorio
from aurora.sessao import apartamento_da_sessao

LIVRE = "livre"
_FORMATO_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _normalizar(texto: str) -> str:
    """Minúsculas, sem acento e sem separadores, para comparar nomes de área."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


def resolver_area(area: str) -> dict | None:
    """Aceita o id (`salao-de-festas`) ou o nome ("Salão de festas")."""
    chave = _normalizar(area or "")
    if not chave:
        return None
    for candidata in repositorio.listar_areas():
        if chave in (_normalizar(candidata["id"]), _normalizar(candidata["nome"])):
            return candidata
    return None


def _data_valida(data: str) -> bool:
    if not isinstance(data, str) or not _FORMATO_DATA.match(data.strip()):
        return False
    try:
        datetime.strptime(data.strip(), "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _erro_area_data(area: str, data: str) -> tuple[dict | None, dict | None]:
    """Devolve (area resolvida, erro). Só um dos dois vem preenchido."""
    resolvida = resolver_area(area)
    if resolvida is None:
        return None, {
            "erro": f"Área '{area}' não existe. Use listar_areas para ver as áreas válidas."
        }
    if not _data_valida(data):
        return None, {"erro": f"Data '{data}' inválida. Use o formato AAAA-MM-DD."}
    return resolvida, None


# ------------------------------------------------------------------ reservas


async def listar_areas() -> dict:
    """Lista as áreas comuns do condomínio com id, nome e taxa de reserva (0 = sem taxa)."""
    areas = await asyncio.to_thread(repositorio.listar_areas)
    return {"areas": areas}


async def listar_minhas_reservas(tool_context: ToolContext) -> dict:
    """Lista as reservas ativas do morador desta sessão (código, área e data)."""
    apartamento = apartamento_da_sessao(tool_context)
    reservas = await asyncio.to_thread(repositorio.listar_reservas_ativas, apartamento)
    return {"reservas": reservas}


async def consultar_disponibilidade(
    area: str, data: str, tool_context: ToolContext
) -> dict:
    """Consulta se uma área está livre ou ocupada numa data.

    Args:
        area: id ou nome da área (por exemplo "salao-de-festas" ou "Salão de festas").
        data: data no formato AAAA-MM-DD.
    """
    resolvida, erro = _erro_area_data(area, data)
    if erro:
        return erro
    livre = await asyncio.to_thread(
        repositorio.data_disponivel, resolvida["id"], data.strip()
    )
    return {
        "area": resolvida["id"],
        "data": data.strip(),
        "situacao": LIVRE if livre else repositorio.OCUPADA,
    }


async def reservar_area(area: str, data: str, tool_context: ToolContext) -> dict:
    """Reserva uma área comum para o morador desta sessão numa data.

    Áreas com taxa só são gravadas depois que o morador confirma pelo sistema.
    Não pergunte "posso reservar?" antes: chame esta tool direto.

    Args:
        area: id ou nome da área (por exemplo "salao-de-festas" ou "quadra").
        data: data no formato AAAA-MM-DD.
    """
    resolvida, erro = _erro_area_data(area, data)
    if erro:
        return erro
    apartamento = apartamento_da_sessao(tool_context)
    resultado = await asyncio.to_thread(
        repositorio.criar_reserva, apartamento, resolvida["id"], data.strip()
    )
    resposta = {
        "resultado": resultado.resultado,
        "area": resolvida["id"],
        "data": data.strip(),
    }
    if resultado.codigo:
        resposta["codigo"] = resultado.codigo
    return resposta


async def cancelar_minha_reserva(
    area: str, data: str, tool_context: ToolContext
) -> dict:
    """Cancela a reserva ativa do morador desta sessão numa área e data.

    Só cancela reservas do próprio morador; qualquer outra devolve nao_encontrada.

    Args:
        area: id ou nome da área.
        data: data no formato AAAA-MM-DD.
    """
    resolvida, erro = _erro_area_data(area, data)
    if erro:
        return erro
    apartamento = apartamento_da_sessao(tool_context)
    resultado = await asyncio.to_thread(
        repositorio.cancelar_reserva, apartamento, resolvida["id"], data.strip()
    )
    return {"resultado": resultado, "area": resolvida["id"], "data": data.strip()}


async def exige_confirmacao_reserva(
    area: str, data: str, tool_context: ToolContext = None
) -> bool:
    """Decide em código se a reserva fica pendente: área válida, taxa > 0 e data livre.

    Área sem taxa, área ou data inválida e data ocupada seguem direto para a
    tool, que responde normalmente (sem pendência e sem revelar o dono).
    """
    resolvida = await asyncio.to_thread(resolver_area, area)
    if resolvida is None or not _data_valida(data):
        return False
    if not resolvida["taxa"] > 0:
        return False
    return await asyncio.to_thread(
        repositorio.data_disponivel, resolvida["id"], data.strip()
    )


# ---------------------------------------------------------------- visitantes


async def listar_meus_visitantes(tool_context: ToolContext) -> dict:
    """Lista os visitantes autorizados pelo morador desta sessão (nome e data)."""
    apartamento = apartamento_da_sessao(tool_context)
    visitantes = await asyncio.to_thread(repositorio.listar_visitantes, apartamento)
    return {"visitantes": visitantes}


async def autorizar_visitante(nome: str, data: str, tool_context: ToolContext) -> dict:
    """Autoriza a entrada de um visitante no prédio, em nome do morador desta sessão.

    A autorização só é gravada depois que o morador confirma pelo sistema.
    Não pergunte "posso autorizar?" antes: chame esta tool direto.

    Args:
        nome: nome completo do visitante.
        data: data da visita no formato AAAA-MM-DD.
    """
    nome = (nome or "").strip()
    if not nome:
        return {"erro": "Informe o nome do visitante."}
    if not _data_valida(data):
        return {"erro": f"Data '{data}' inválida. Use o formato AAAA-MM-DD."}
    apartamento = apartamento_da_sessao(tool_context)
    autorizado = await asyncio.to_thread(
        repositorio.autorizar_visitante, apartamento, nome, data.strip()
    )
    return {"resultado": "autorizado", **autorizado}


# ----------------------------------------------------------------- registro

TOOLS_RESERVAS = [
    FunctionTool(listar_areas),
    FunctionTool(listar_minhas_reservas),
    FunctionTool(consultar_disponibilidade),
    FunctionTool(reservar_area, require_confirmation=exige_confirmacao_reserva),
    FunctionTool(cancelar_minha_reserva),
]

TOOLS_VISITANTES = [
    FunctionTool(listar_meus_visitantes),
    FunctionTool(autorizar_visitante, require_confirmation=True),
]
