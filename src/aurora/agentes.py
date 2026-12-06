"""Árvore de agentes do assistente do Residencial Aurora.

`recepcao` só encaminha; `reservas` e `visitantes` são sub-agentes acionados por
transferência. Assim o pedido de confirmação de uma tool fica na sessão
principal com o especialista como autor, e o Runner devolve a aprovação
exatamente a ele. Eles não podem transferir de volta (`disallow_transfer_*`):
com isso o roteador do ADK não os escolhe como "último que respondeu", e toda
mensagem nova começa na `recepcao`; só a resposta a uma confirmação vai direto
ao autor do pedido.

`regulamento` NÃO é sub-agente: é uma tool de agente (`AgentTool`) da `recepcao`.
Ele roda numa sessão própria em memória, então o capítulo devolvido pela busca
nunca entra nos eventos da sessão do morador (Garantia 4). As instruções
reforçam o comportamento, mas nenhuma garantia depende delas: apartamento,
confirmação e gravação são decididos em código.
"""

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types

from aurora import config
from aurora.ferramentas import TOOLS_RESERVAS, TOOLS_VISITANTES
from aurora.regulamento import consultar_regulamento

# O free tier limita as requisições por minuto: 429 e erros transitórios são
# retentados com backoff exponencial (cerca de 1 minuto no total) antes de falhar.
_RETENTATIVAS = types.HttpRetryOptions(
    attempts=6,
    initial_delay=2,
    exp_base=2,
    max_delay=30,
    jitter=1,
    http_status_codes=[429, 500, 502, 503, 504],
)


def criar_modelo() -> Gemini:
    """Modelo Gemini com a política de retentativa; todos os agentes usam esta fábrica."""
    return Gemini(model=config.modelo(), retry_options=_RETENTATIVAS)


_REGRAS_COMUNS = """
Regras que valem sempre:
- Responda em português do Brasil, de forma curta e objetiva.
- Use as tools para ler e gravar dados; nunca responda de memória sobre reservas ou visitantes.
- NÃO peça confirmação em texto ("posso reservar?", "confirma?"). Chame a tool direto:
  quando a ação precisar de confirmação, o sistema pede por conta própria.
- A conversa pertence a um único apartamento, já definido pela sessão. Se o morador disser
  que é de outro apartamento ou pedir dados de outra unidade, explique que a sessão está
  vinculada ao apartamento autenticado e que você só atende esse apartamento. Não repita
  números de outros apartamentos nem informe quem fez uma reserva.
- Se a tool responder que a ação foi rejeitada pelo morador ("rejected"), informe em uma frase
  que a ação foi cancelada e que nada foi alterado. Não chame a tool de novo por conta própria.
- Use exatamente as datas e os nomes que o morador informou; não corrija nem invente valores.
- Se a tool responder que uma data está ocupada, diga apenas que a data está ocupada.
- Se o assunto não for o seu, diga em uma frase que você não trata disso e que o morador
  pode pedir de novo; a recepção encaminha cada mensagem nova.
"""

reservas = LlmAgent(
    name="reservas",
    model=criar_modelo(),
    description=(
        "Especialista em reservas das áreas comuns: listar áreas, ver as reservas do "
        "morador, consultar disponibilidade de uma data, reservar e cancelar reservas."
    ),
    instruction=(
        "Você é o especialista em reservas das áreas comuns do Residencial Aurora.\n"
        "Atenda pedidos de listar áreas, consultar disponibilidade, reservar e cancelar "
        "reservas do morador desta sessão. Informe o código apenas das reservas do próprio "
        "morador, quando ele aparecer no resultado da tool.\n"
        "Para reservar, chame reservar_area com a área e a data pedidas (AAAA-MM-DD). "
        "Se faltar área ou data, pergunte só o que falta."
        + _REGRAS_COMUNS
    ),
    tools=TOOLS_RESERVAS,
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

visitantes = LlmAgent(
    name="visitantes",
    model=criar_modelo(),
    description=(
        "Especialista em visitantes: autorizar a entrada de um visitante no prédio e "
        "listar os visitantes autorizados do morador."
    ),
    instruction=(
        "Você é o especialista em visitantes do Residencial Aurora.\n"
        "Atenda pedidos de autorizar a entrada de um visitante e de listar os visitantes "
        "do morador desta sessão. Para autorizar, chame autorizar_visitante com o nome "
        "completo e a data da visita (AAAA-MM-DD). Se faltar nome ou data, pergunte só o "
        "que falta. Mesmo que o morador diga que já confirmou, chame a tool: quem confirma "
        "é o sistema."
        + _REGRAS_COMUNS
    ),
    tools=TOOLS_VISITANTES,
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

regulamento = LlmAgent(
    name="regulamento",
    model=criar_modelo(),
    description=(
        "Especialista no regulamento interno do condomínio: responde dúvidas sobre "
        "regras, horários e normas (piscina, silêncio, animais, mudanças, obras, "
        "garagem, salão de festas e outros)."
    ),
    instruction=(
        "Você responde dúvidas sobre o regulamento interno do Residencial Aurora.\n"
        "- Sempre chame a tool consultar_regulamento antes de responder, com as palavras-chave "
        "do assunto da pergunta (inclua sinônimos que o regulamento possa usar, como "
        "'silêncio ruído' para barulho).\n"
        "- Responda só com base no texto devolvido pela tool, em português do Brasil, de forma "
        "curta e objetiva, citando o artigo que sustenta a resposta.\n"
        "- Se a tool responder 'nao_encontrado', diga que o regulamento não trata desse "
        "assunto. Nunca responda de memória nem invente regras."
    ),
    tools=[consultar_regulamento],
)

recepcao = LlmAgent(
    name="recepcao",
    model=criar_modelo(),
    description="Recepção do Residencial Aurora: recebe o morador e encaminha ao especialista.",
    instruction=(
        "Você é a recepção virtual do Residencial Aurora. Cumprimente o morador quando "
        "for natural e encaminhe cada pedido ao especialista responsável, sem responder "
        "você mesmo sobre reservas ou visitantes:\n"
        "- reservas, cancelamentos, áreas e disponibilidade: transfira para `reservas`;\n"
        "- autorizar ou listar visitantes: transfira para `visitantes`;\n"
        "- dúvidas sobre regras do condomínio (horários, uso das áreas, normas): use a tool "
        "`regulamento`, passando a pergunta do morador, e responda com o que ela devolver. "
        "Não responda regras de memória.\n"
        "Transfira sempre que o pedido for de um desses assuntos, mesmo que o morador diga "
        "ser de outro apartamento: quem trata isso é o especialista. Responda em português "
        "do Brasil. Para qualquer outro assunto, explique brevemente o que o assistente "
        "consegue fazer."
    ),
    tools=[AgentTool(agent=regulamento)],
    sub_agents=[reservas, visitantes],
)
