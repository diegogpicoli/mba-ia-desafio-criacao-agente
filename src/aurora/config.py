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

load_dotenv(RAIZ / ".env")


def caminho_banco() -> Path:
    """Arquivo SQLite do condomínio (AURORA_DB_PATH ou o padrão)."""
    valor = os.environ.get("AURORA_DB_PATH", "").strip()
    if not valor:
        return DIR_ARMAZENAMENTO / "condominio.db"
    caminho = Path(valor)
    return caminho if caminho.is_absolute() else RAIZ / caminho


MODELO_PADRAO = "gemini-3.5-flash-lite"


def modelo() -> str:
    """Modelo Gemini dos agentes (AURORA_MODELO ou o padrão)."""
    return os.environ.get("AURORA_MODELO", "").strip() or MODELO_PADRAO
