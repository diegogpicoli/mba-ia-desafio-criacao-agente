"""Conexão SQLite e criação do schema.

As regras de integridade moram aqui, no banco:
- `ux_reserva_ativa`: índice único parcial, uma reserva ativa por (area, data);
- `reservas.codigo` é chave primária;
- `sessoes` registra o apartamento de cada sessão e não é apagada pela restauração;
- `contador_codigos` guarda o último número emitido e nunca volta atrás.
"""

import sqlite3

from aurora import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS areas (
    id    TEXT PRIMARY KEY,
    nome  TEXT NOT NULL,
    taxa  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS apartamentos (
    numero  TEXT PRIMARY KEY,
    morador TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservas (
    codigo        TEXT PRIMARY KEY,
    apartamento   TEXT NOT NULL REFERENCES apartamentos(numero),
    area          TEXT NOT NULL REFERENCES areas(id),
    data          TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('ativa', 'cancelada')),
    criada_em     TEXT NOT NULL,
    cancelada_em  TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_reserva_ativa
    ON reservas (area, data) WHERE status = 'ativa';

CREATE TABLE IF NOT EXISTS visitantes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    apartamento TEXT NOT NULL REFERENCES apartamentos(numero),
    nome        TEXT NOT NULL,
    data        TEXT NOT NULL,
    criado_em   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessoes (
    session_id  TEXT PRIMARY KEY,
    apartamento TEXT NOT NULL REFERENCES apartamentos(numero),
    criada_em   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contador_codigos (
    id     INTEGER PRIMARY KEY CHECK (id = 1),
    ultimo INTEGER NOT NULL
);
"""


def conectar() -> sqlite3.Connection:
    """Abre uma conexão nova (uma por operação).

    `isolation_level=None` deixa as transações explícitas (BEGIN IMMEDIATE)
    sob controle do repositório.
    """
    caminho = config.BANCO_CONDOMINIO
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(caminho, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def criar_schema(conn: sqlite3.Connection) -> None:
    """Cria tabelas e índices se não existirem (idempotente)."""
    conn.executescript(SCHEMA)
    conn.execute("INSERT OR IGNORE INTO contador_codigos (id, ultimo) VALUES (1, 0)")
