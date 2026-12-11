"""API HTTP: traduce HTTP a casos de uso. Sin reglas de negocio aquí."""

from collections.abc import Iterable
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, Response

from app.application.conciliar import conciliar_archivos
from app.application.exportar import dinero, exportar_csv
from app.application.recibir_aviso import Cuentas, recibir_aviso
from app.config import cuenta_debe, cuenta_haber, max_aviso_bytes, samples_dir, webhook_secret
from app.domain.lectura import ColumnasFaltantes
from app.domain.modelos import CausaRechazo, Pago, RespuestaAviso, Resultado, ResultadoAviso
from app.infrastructure.db import crear_pool
from app.infrastructure.repositorio import RepositorioPostgres
from app.infrastructure.repositorio_avisos import RepositorioAvisos


class Repositorio(Protocol):
    def guardar_conciliacion(self, resultado: Resultado, resultado_csv: str) -> None: ...
    def ultimo_resultado_csv(self) -> str | None: ...
    def comprobar(self) -> None: ...
    def pagos_de_avisos(self, referencias: Iterable[str]) -> list[Pago]: ...


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    pool = crear_pool()
    pool.open(wait=True)  # conexión abierta al arrancar
    app.state.repositorio = RepositorioPostgres(pool)
    app.state.repo_avisos = RepositorioAvisos(pool)
    try:
        yield
    finally:
        pool.close()  # y cerrada al apagar


app = FastAPI(title="Conciliador Sudcorp", lifespan=ciclo_de_vida)


def obtener_repositorio() -> Repositorio:
    return app.state.repositorio


RepoDep = Annotated[Repositorio, Depends(obtener_repositorio)]


def obtener_repo_avisos() -> RepositorioAvisos:
    return app.state.repo_avisos


RepoAvisosDep = Annotated[RepositorioAvisos, Depends(obtener_repo_avisos)]


def _json(resultado: Resultado) -> dict:
    return {
        "facturas": [
            {
                "factura": r.factura.factura,
                "empresa": r.factura.empresa,
                "cliente": r.factura.cliente,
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


PAGINA_INICIO = (Path(__file__).parent / "panel.html").read_text(encoding="utf-8")
# Copia en HTML de docs/manual-usuario.md; hay que regenerarla si el manual cambia.
PAGINA_MANUAL = (Path(__file__).parent / "manual.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def inicio():
    return PAGINA_INICIO


IMAGENES_MANUAL = Path(__file__).resolve().parents[2] / "docs" / "img"


@app.get("/manual/img/{nombre}", include_in_schema=False)
def imagen_manual(nombre: str):
    ruta = IMAGENES_MANUAL / nombre
    if "/" in nombre or ruta.suffix != ".png" or not ruta.is_file():
        raise HTTPException(404, "Imagen no disponible")
    return Response(ruta.read_bytes(), media_type="image/png")


@app.get("/manual", response_class=HTMLResponse, include_in_schema=False)
def manual():
    return PAGINA_MANUAL


def _conciliar_y_guardar(facturas_csv: bytes, pagos_csv: bytes, repo: Repositorio):
    try:
        resultado = conciliar_archivos(facturas_csv, pagos_csv, repo.pagos_de_avisos)
    except ColumnasFaltantes as error:
        return JSONResponse(status_code=422, content={"detalle": str(error)})
    repo.guardar_conciliacion(resultado, exportar_csv(resultado))
    return _json(resultado)


@app.post("/conciliar")
async def conciliar(
    facturas: Annotated[UploadFile, File()],
    pagos: Annotated[UploadFile, File()],
    repo: RepoDep,
):
    return _conciliar_y_guardar(await facturas.read(), await pagos.read(), repo)


# Lista cerrada: evita servir otros archivos. Los avisos de muestra traen su firma aparte.
ARCHIVOS_MUESTRA = {
    "facturas.csv",
    "pagos.csv",
    "aviso1.json",
    "aviso1.firma",
    "aviso3.json",
    "aviso3.firma",
}


def _tipo_muestra(nombre: str) -> str:
    return "text/csv; charset=utf-8" if nombre.endswith(".csv") else "text/plain; charset=utf-8"


@app.get("/muestra/{nombre}")
def descargar_muestra(nombre: str):
    """Descarga un CSV de muestra para probar la conciliación."""
    ruta = Path(samples_dir()) / nombre
    if nombre not in ARCHIVOS_MUESTRA or not ruta.is_file():
        raise HTTPException(404, "Archivo de muestra no disponible")
    return Response(
        ruta.read_bytes(),
        media_type=_tipo_muestra(nombre),
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@app.post("/conciliar/muestra")
def conciliar_muestra(repo: RepoDep):
    """Concilia los CSV de muestra del enunciado (para probar sin tener archivos a mano)."""
    carpeta = Path(samples_dir())
    try:
        facturas = (carpeta / "facturas.csv").read_bytes()
        pagos = (carpeta / "pagos.csv").read_bytes()
    except OSError:
        raise HTTPException(404, "No hay archivos de muestra en el servidor") from None
    return _conciliar_y_guardar(facturas, pagos, repo)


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


HTTP_POR_CAUSA = {
    CausaRechazo.FIRMA: 401,
    CausaRechazo.TAMANO: 413,
    CausaRechazo.CONTENIDO: 422,
    CausaRechazo.NEGOCIO: 422,
}


def _respuesta_aviso(r: RespuestaAviso) -> JSONResponse:
    cuerpo: dict = {"resultado": r.resultado.value}
    if r.transaccion:
        cuerpo["transaccion"] = r.transaccion
    if r.motivo:
        cuerpo["motivo"] = r.motivo
    if r.resultado is ResultadoAviso.ACEPTADO:
        cuerpo["asiento"] = r.asiento.a_dict() if r.asiento else None
        cuerpo["factura"] = {
            "factura": r.factura.factura.factura,
            "estado": r.factura.estado.value,
            "cobrado": dinero(r.factura.cobrado),
            "saldo": dinero(r.factura.saldo),
        }
        return JSONResponse(cuerpo, status_code=200)
    estado = 409 if r.resultado is ResultadoAviso.DUPLICADO else HTTP_POR_CAUSA[r.causa]
    return JSONResponse(cuerpo, status_code=estado)


async def _leer_limitado(request: Request, maximo: int) -> bytes:
    """Cuerpo crudo (los bytes que se firmaron), sin leer más de maximo + 1 bytes."""
    recibido = bytearray()
    async for trozo in request.stream():
        recibido += trozo
        if len(recibido) > maximo:
            break
    return bytes(recibido)


@app.post("/avisos")
async def recibir(
    request: Request,
    repo: RepoAvisosDep,
    x_firma: Annotated[str | None, Header()] = None,
):
    maximo = max_aviso_bytes()
    cuerpo = await _leer_limitado(request, maximo)  # crudo: nunca re-serializar antes de firmar
    respuesta = await run_in_threadpool(
        recibir_aviso,
        repo.sesion,
        webhook_secret().encode(),
        Cuentas(cuenta_debe(), cuenta_haber()),
        cuerpo,
        x_firma,
        maximo,
    )
    return _respuesta_aviso(respuesta)


@app.get("/avisos")
def listar_avisos(repo: RepoAvisosDep):
    return repo.listar()
