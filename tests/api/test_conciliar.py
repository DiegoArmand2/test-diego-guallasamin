from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import main

RAIZ = Path(__file__).resolve().parents[2]


class RepoFalso:
    def __init__(self):
        self.csv = None
        self.guardados = 0

    def guardar_conciliacion(self, resultado, resultado_csv):
        self.csv, self.guardados = resultado_csv, self.guardados + 1

    def ultimo_resultado_csv(self):
        return self.csv

    def comprobar(self):
        pass


@pytest.fixture
def cliente():
    repo = RepoFalso()
    main.app.dependency_overrides[main.obtener_repositorio] = lambda: repo
    # sin `with`: no se ejecuta el ciclo de vida que abriría la base real
    yield TestClient(main.app), repo
    main.app.dependency_overrides.clear()


def archivos():
    return {
        "facturas": ("facturas.csv", (RAIZ / "samples/facturas.csv").read_bytes()),
        "pagos": ("pagos.csv", (RAIZ / "samples/pagos.csv").read_bytes()),
    }


def test_conciliar_200(cliente):
    c, repo = cliente
    r = c.post("/conciliar", files=archivos())
    assert r.status_code == 200
    cuerpo = r.json()
    assert len(cuerpo["facturas"]) == 10 and cuerpo["totales"]["USD"]["saldo"] == "3545.20"
    assert cuerpo["pagos_sin_factura"][0]["transaccion"] == "TX-90010" and repo.guardados == 1


def test_conciliar_columnas_faltantes_422(cliente):
    c, repo = cliente
    f = archivos()
    f["facturas"] = ("facturas.csv", b"factura,empresa\nA,B\n")
    r = c.post("/conciliar", files=f)
    assert r.status_code == 422 and "moneda" in r.json()["detalle"] and repo.guardados == 0


def test_resultado_csv_404_y_luego_200(cliente):
    c, _ = cliente
    assert c.get("/resultado.csv").status_code == 404
    c.post("/conciliar", files=archivos())
    r = c.get("/resultado.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "# TOTALES POR MONEDA" in r.content.decode("utf-8")
