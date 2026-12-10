from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import main

RAIZ = Path(__file__).resolve().parents[2]


class RepoFalso:
    def __init__(self):
        self.csv = None
        self.guardados = 0
        self.de_avisos = []

    def guardar_conciliacion(self, resultado, resultado_csv):
        self.csv, self.guardados = resultado_csv, self.guardados + 1

    def ultimo_resultado_csv(self):
        return self.csv

    def comprobar(self):
        pass

    def pagos_de_avisos(self, referencias):
        return [p for p in self.de_avisos if p.referencia in set(referencias)]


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


def test_conciliar_incluye_pagos_llegados_por_aviso(cliente):  # US1-AC4 de la Parte 2
    from decimal import Decimal

    from app.domain.modelos import EstadoPago, Pago

    c, repo = cliente
    repo.de_avisos = [
        Pago("TX-90013", "", "EC-001-001-000104", "USD", Decimal("95.20"), EstadoPago.APROBADO, 0)
    ]
    cuerpo = c.post("/conciliar", files=archivos()).json()
    f104 = next(f for f in cuerpo["facturas"] if f["factura"] == "EC-001-001-000104")
    assert f104["estado"] == "Pagada" and cuerpo["totales"]["USD"]["cobrado"] == "575.70"
    assert cuerpo["totales"]["USD"]["saldo"] == "3450.00"


def test_pagina_de_inicio(cliente):
    c, _ = cliente
    r = c.get("/")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Conciliador de cobros" in r.text and "/conciliar/muestra" in r.text
    assert "Recepción de avisos de pago" in r.text


def test_conciliar_con_archivos_de_muestra(cliente):
    c, repo = cliente
    r = c.post("/conciliar/muestra")
    assert r.status_code == 200 and len(r.json()["facturas"]) == 10 and repo.guardados == 1
    assert r.json()["facturas"][0]["cliente"] == "Alimentos Andinos S.A."


def test_muestra_inexistente_404(cliente, monkeypatch):
    c, _ = cliente
    monkeypatch.setenv("SAMPLES_DIR", "/no/existe")
    assert c.post("/conciliar/muestra").status_code == 404
