"""API FastAPI: rotas de verificação (leitura direta, sem modelo)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from aurora import repositorio, restaurar


@asynccontextmanager
async def _ciclo_de_vida(_app: FastAPI):
    restaurar.garantir_base_inicializada()
    yield


app = FastAPI(title="Residencial Aurora", lifespan=_ciclo_de_vida)


@app.get("/apartamentos/{numero}/reservas")
def reservas_do_apartamento(numero: str) -> list[dict]:
    return repositorio.listar_reservas_ativas(numero)


@app.get("/apartamentos/{numero}/visitantes")
def visitantes_do_apartamento(numero: str) -> list[dict]:
    return repositorio.listar_visitantes(numero)
