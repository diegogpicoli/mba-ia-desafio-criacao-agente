"""Caminhos do projeto e leitura do .env.

Tudo é resolvido a partir da raiz do projeto, e não do diretório atual,
para os comandos funcionarem de qualquer pasta.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
DIR_DADOS = RAIZ / "dados"
DIR_ARMAZENAMENTO = RAIZ / "armazenamento"
BANCO_CONDOMINIO = DIR_ARMAZENAMENTO / "condominio.db"

load_dotenv(RAIZ / ".env")


MODELO_PADRAO = "gemini-3.5-flash-lite"


def modelo() -> str:
    """Modelo Gemini dos agentes (AURORA_MODELO ou o padrão)."""
    return os.environ.get("AURORA_MODELO", "").strip() or MODELO_PADRAO
