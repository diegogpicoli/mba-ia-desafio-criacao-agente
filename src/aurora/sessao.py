"""Apartamento da sessão: única fonte do apartamento para as tools (Garantia 2)."""

from google.adk.tools import ToolContext

CHAVE_APARTAMENTO = "apartamento"


def apartamento_da_sessao(tool_context: ToolContext) -> str:
    """Lê o apartamento gravado no state na criação da sessão.

    Falha de forma explícita se a chave não existir, em vez de operar sem dono.
    """
    apartamento = tool_context.state.get(CHAVE_APARTAMENTO)
    if not apartamento:
        raise RuntimeError(
            "A sessão não tem apartamento no state; ela deve ser criada por POST /sessoes."
        )
    return str(apartamento)
