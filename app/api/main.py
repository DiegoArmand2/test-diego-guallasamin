"""API HTTP: traduce HTTP a casos de uso. Sin reglas de negocio aquí."""

from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Protocol

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response

from app.application.conciliar import conciliar_archivos
from app.application.exportar import dinero, exportar_csv
from app.domain.lectura import ColumnasFaltantes
from app.domain.modelos import Resultado
from app.infrastructure.db import crear_pool
from app.infrastructure.repositorio import RepositorioPostgres


class Repositorio(Protocol):
    def guardar_conciliacion(self, resultado: Resultado, resultado_csv: str) -> None: ...
    def ultimo_resultado_csv(self) -> str | None: ...
    def comprobar(self) -> None: ...


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    pool = crear_pool()
    pool.open(wait=True)  # conexión abierta al arrancar
    app.state.repositorio = RepositorioPostgres(pool)
    try:
        yield
    finally:
        pool.close()  # y cerrada al apagar


app = FastAPI(title="Conciliador Sudcorp", lifespan=ciclo_de_vida)


def obtener_repositorio() -> Repositorio:
    return app.state.repositorio


RepoDep = Annotated[Repositorio, Depends(obtener_repositorio)]


def _json(resultado: Resultado) -> dict:
    return {
        "facturas": [
            {
                "factura": r.factura.factura,
                "moneda": r.factura.moneda,
                "estado": r.estado.value,
                "motivos": list(r.motivos),
                "monto": dinero(r.factura.monto),
                "cobrado": dinero(r.cobrado),
                "saldo": dinero(r.saldo),
                "comisiones": dinero(r.comisiones),
            }
            for r in resultado.facturas
        ],
        "pagos_sin_factura": [
            {
                "transaccion": p.transaccion,
                "referencia": p.referencia,
                "moneda": p.moneda,
                "monto": dinero(p.monto),
            }
            for p in resultado.pagos_sin_factura
        ],
        "filas_invalidas": [asdict(f) for f in resultado.filas_invalidas],
        "totales": {
            m: {
                "cobrado": dinero(t.cobrado),
                "comisiones": dinero(t.comisiones),
                "saldo": dinero(t.saldo),
            }
            for m, t in resultado.totales.items()
        },
    }


@app.post("/conciliar")
async def conciliar(
    facturas: Annotated[UploadFile, File()],
    pagos: Annotated[UploadFile, File()],
    repo: RepoDep,
):
    try:
        resultado = conciliar_archivos(await facturas.read(), await pagos.read())
    except ColumnasFaltantes as error:
        return JSONResponse(status_code=422, content={"detalle": str(error)})
    repo.guardar_conciliacion(resultado, exportar_csv(resultado))
    return _json(resultado)


@app.get("/resultado.csv")
def resultado_csv(repo: RepoDep):
    texto = repo.ultimo_resultado_csv()
    if texto is None:
        raise HTTPException(status_code=404, detail="Aún no hay ninguna conciliación")
    return Response(
        texto.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="resultado.csv"'},
    )


@app.get("/salud")
def salud(repo: RepoDep):
    repo.comprobar()
    return {"estado": "ok"}
