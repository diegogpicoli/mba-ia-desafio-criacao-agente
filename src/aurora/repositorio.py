"""Operações de leitura e escrita do condomínio.

Todas recebem o apartamento como argumento explícito e devolvem resultados
explícitos (`criada`, `ocupada`, `cancelada`, `nao_encontrada`) em vez de
lançar exceção para situações normais de negócio.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

from aurora import banco

CRIADA = "criada"
OCUPADA = "ocupada"
CANCELADA = "cancelada"
NAO_ENCONTRADA = "nao_encontrada"

_SQLITE_CONSTRAINT_UNIQUE = 2067  # SQLITE_CONSTRAINT_UNIQUE


@dataclass(frozen=True)
class ResultadoReserva:
    resultado: str  # CRIADA ou OCUPADA
    codigo: str | None = None  # só preenchido quando criada


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- leituras


def listar_reservas_ativas(apartamento: str) -> list[dict]:
    conn = banco.conectar()
    try:
        linhas = conn.execute(
            "SELECT codigo, area, data FROM reservas "
            "WHERE apartamento = ? AND status = 'ativa' ORDER BY data, codigo",
            (apartamento,),
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conn.close()


def listar_visitantes(apartamento: str) -> list[dict]:
    conn = banco.conectar()
    try:
        linhas = conn.execute(
            "SELECT nome, data FROM visitantes WHERE apartamento = ? ORDER BY data, id",
            (apartamento,),
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conn.close()


def obter_area(area: str) -> dict | None:
    conn = banco.conectar()
    try:
        linha = conn.execute(
            "SELECT id, nome, taxa FROM areas WHERE id = ?", (area,)
        ).fetchone()
        return dict(linha) if linha else None
    finally:
        conn.close()


def listar_areas() -> list[dict]:
    conn = banco.conectar()
    try:
        linhas = conn.execute("SELECT id, nome, taxa FROM areas ORDER BY id").fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conn.close()


def area_existe(area: str) -> bool:
    return obter_area(area) is not None


def apartamento_existe(numero: str) -> bool:
    conn = banco.conectar()
    try:
        linha = conn.execute(
            "SELECT 1 FROM apartamentos WHERE numero = ?", (numero,)
        ).fetchone()
        return linha is not None
    finally:
        conn.close()


def apartamento_da_sessao_registrada(session_id: str) -> str | None:
    """Apartamento registrado para a sessão, ou None se ela não existe."""
    conn = banco.conectar()
    try:
        linha = conn.execute(
            "SELECT apartamento FROM sessoes WHERE session_id = ?", (session_id,)
        ).fetchone()
        return linha["apartamento"] if linha else None
    finally:
        conn.close()


def data_disponivel(area: str, data: str) -> bool:
    """True se não há reserva ativa da área na data. Nunca revela o dono."""
    conn = banco.conectar()
    try:
        linha = conn.execute(
            "SELECT 1 FROM reservas WHERE area = ? AND data = ? AND status = 'ativa' LIMIT 1",
            (area, data),
        ).fetchone()
        return linha is None
    finally:
        conn.close()


# ---------------------------------------------------------------- escritas


def criar_reserva(apartamento: str, area: str, data: str) -> ResultadoReserva:
    """Grava a reserva com INSERT direto; o índice único decide a disputa.

    Incremento do contador e INSERT ficam na mesma transação: se a data
    estiver ocupada, o rollback desfaz também o incremento.
    """
    conn = banco.conectar()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("UPDATE contador_codigos SET ultimo = ultimo + 1 WHERE id = 1")
            (ultimo,) = conn.execute("SELECT ultimo FROM contador_codigos WHERE id = 1").fetchone()
            codigo = f"AUR-{ultimo:06d}"
            conn.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data, status, criada_em) "
                "VALUES (?, ?, ?, ?, 'ativa', ?)",
                (codigo, apartamento, area, data, _agora()),
            )
            conn.execute("COMMIT")
            return ResultadoReserva(CRIADA, codigo)
        except sqlite3.IntegrityError as erro:
            conn.execute("ROLLBACK")
            if (
                getattr(erro, "sqlite_errorcode", None) == _SQLITE_CONSTRAINT_UNIQUE
                and "reservas.area" in str(erro)
            ):
                return ResultadoReserva(OCUPADA)
            raise
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def cancelar_reserva(apartamento: str, area: str, data: str) -> str:
    """Cancelamento lógico, restrito às reservas ativas do próprio apartamento."""
    conn = banco.conectar()
    try:
        cursor = conn.execute(
            "UPDATE reservas SET status = 'cancelada', cancelada_em = ? "
            "WHERE apartamento = ? AND area = ? AND data = ? AND status = 'ativa'",
            (_agora(), apartamento, area, data),
        )
        return CANCELADA if cursor.rowcount > 0 else NAO_ENCONTRADA
    finally:
        conn.close()


def autorizar_visitante(apartamento: str, nome: str, data: str) -> dict:
    conn = banco.conectar()
    try:
        conn.execute(
            "INSERT INTO visitantes (apartamento, nome, data, criado_em) VALUES (?, ?, ?, ?)",
            (apartamento, nome, data, _agora()),
        )
        return {"nome": nome, "data": data}
    finally:
        conn.close()


def registrar_sessao(session_id: str, apartamento: str) -> None:
    conn = banco.conectar()
    try:
        conn.execute(
            "INSERT INTO sessoes (session_id, apartamento, criada_em) VALUES (?, ?, ?)",
            (session_id, apartamento, _agora()),
        )
    finally:
        conn.close()
