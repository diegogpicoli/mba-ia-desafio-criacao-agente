"""Restauração do estado inicial a partir de dados/ (somente leitura)."""

import json
import sqlite3

from aurora import banco, config


def _ler(nome: str) -> list[dict]:
    with open(config.DIR_DADOS / nome, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def carregar_estado_inicial(conn: sqlite3.Connection) -> None:
    """Upsert de áreas e apartamentos; recarrega reservas e visitantes.

    O contador de códigos nunca é reiniciado (só criado por `criar_schema`).
    """
    areas = _ler("areas.json")
    apartamentos = _ler("apartamentos.json")
    reservas = _ler("reservas.json")
    visitantes = _ler("visitantes.json")

    conn.execute("BEGIN IMMEDIATE")
    try:
        for a in areas:
            conn.execute(
                "INSERT INTO areas (id, nome, taxa) VALUES (?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET nome = excluded.nome, taxa = excluded.taxa",
                (a["id"], a["nome"], a["taxa"]),
            )
        for ap in apartamentos:
            conn.execute(
                "INSERT INTO apartamentos (numero, morador) VALUES (?, ?) "
                "ON CONFLICT(numero) DO UPDATE SET morador = excluded.morador",
                (ap["numero"], ap["morador"]),
            )
        conn.execute("DELETE FROM reservas")
        conn.execute("DELETE FROM visitantes")
        for r in reservas:
            conn.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data, status, criada_em) "
                "VALUES (?, ?, ?, ?, 'ativa', datetime('now'))",
                (r["codigo"], r["apartamento"], r["area"], r["data"]),
            )
        for v in visitantes:
            conn.execute(
                "INSERT INTO visitantes (apartamento, nome, data, criado_em) "
                "VALUES (?, ?, ?, datetime('now'))",
                (v["apartamento"], v["nome"], v["data"]),
            )
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def restaurar() -> None:
    conn = banco.conectar()
    try:
        banco.criar_schema(conn)
        carregar_estado_inicial(conn)
    finally:
        conn.close()


def garantir_base_inicializada() -> bool:
    """Cria o schema e, só com o banco nunca inicializado (areas vazia),
    faz a carga inicial. Devolve True se carregou."""
    conn = banco.conectar()
    try:
        banco.criar_schema(conn)
        (total,) = conn.execute("SELECT COUNT(*) FROM areas").fetchone()
        if total == 0:
            carregar_estado_inicial(conn)
            return True
        return False
    finally:
        conn.close()


def main() -> None:
    restaurar()
    print(f"Estado inicial restaurado em {config.BANCO_CONDOMINIO}")


if __name__ == "__main__":
    main()
