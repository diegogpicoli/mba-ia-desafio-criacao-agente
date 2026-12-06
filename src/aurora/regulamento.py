"""Consulta ao regulamento interno por capítulo (Garantia 4).

`dados/regulamento.md` é dividido nas linhas `## Capítulo ...`, e a tool
`consultar_regulamento` devolve no máximo **um** capítulo: o mais relevante para
a pergunta. Nunca devolve texto, título ou lista de outros capítulos. Este
módulo só é usado pelo especialista `regulamento`, que roda isolado (AgentTool),
então o texto também não chega ao histórico da sessão do morador.
"""

import asyncio
import re
import unicodedata

from aurora import config

PESO_TITULO = 5
PESO_CORPO = 1
PONTUACAO_MINIMA = 2
TAMANHO_RADICAL = 5

_STOPWORDS = frozenset(
    """
    que qual quais quando onde como quem porque para por com sem sobre mais menos muito
    muita pode posso podem podemos devo deve devem tem tenho temos ter ser sou sao esta
    estao estou foi era hoje ate aos das dos nas nos uma uns umas aqui ali tambem ainda
    ja so seu sua seus suas meu minha meus minhas nosso nossa eles elas ele ela isso isto
    essa esse esses essas aquele aquela condominio residencial aurora regra regras
    regulamento horario horarios hora horas funciona funcionam funcionamento permitido
    permitida proibido proibida existe existem fazer faco posso preciso saber gostaria
    queria quero favor informacao informacoes duvida
    """.split()
)

_cache: list[dict] | None = None


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


def _radicais(texto: str) -> set[str]:
    """Palavras de 3+ letras, sem stopwords, reduzidas aos primeiros caracteres."""
    palavras = re.findall(r"[a-z0-9]+", _normalizar(texto))
    return {
        _sem_plural(p)[:TAMANHO_RADICAL]
        for p in palavras
        if len(p) >= 3 and p not in _STOPWORDS
    }


def _sem_plural(palavra: str) -> str:
    return palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra


def carregar_capitulos() -> list[dict]:
    """Capítulos do regulamento como `{titulo, texto}`, na ordem do arquivo."""
    global _cache
    if _cache is None:
        conteudo = (config.DIR_DADOS / "regulamento.md").read_text(encoding="utf-8")
        capitulos: list[dict] = []
        linhas: list[str] = []
        for linha in conteudo.splitlines():
            if linha.startswith("## "):
                if linhas:
                    capitulos.append(_capitulo(linhas))
                linhas = [linha]
            elif linhas:
                linhas.append(linha)
        if linhas:
            capitulos.append(_capitulo(linhas))
        _cache = capitulos
    return _cache


def _capitulo(linhas: list[str]) -> dict:
    return {"titulo": linhas[0][3:].strip(), "texto": "\n".join(linhas).strip()}


def buscar_capitulo(pergunta: str) -> dict | None:
    """Capítulo mais relevante para a pergunta, ou None se nenhum for relevante."""
    termos = _radicais(pergunta or "")
    if not termos:
        return None
    melhor: dict | None = None
    melhor_pontos = 0
    for capitulo in carregar_capitulos():
        # "Capítulo IV: Piscina" -> só "Piscina" (o prefixo é igual em todos os títulos)
        no_titulo = _radicais(capitulo["titulo"].partition(":")[2])
        no_corpo = _radicais(capitulo["texto"])
        pontos = sum(
            PESO_TITULO if t in no_titulo else PESO_CORPO
            for t in termos
            if t in no_titulo or t in no_corpo
        )
        if pontos > melhor_pontos:
            melhor, melhor_pontos = capitulo, pontos
    return melhor if melhor_pontos >= PONTUACAO_MINIMA else None


async def consultar_regulamento(pergunta: str) -> dict:
    """Consulta o regulamento interno e devolve o capítulo mais relevante para a pergunta.

    Args:
        pergunta: a dúvida do morador sobre as regras do condomínio, com as palavras-chave
            do assunto (por exemplo "horário da piscina aos domingos").
    """
    capitulo = await asyncio.to_thread(buscar_capitulo, pergunta)
    if capitulo is None:
        return {"resultado": "nao_encontrado"}
    return {"capitulo": capitulo["titulo"], "texto": capitulo["texto"]}
