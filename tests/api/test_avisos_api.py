import pytest
from fastapi.testclient import TestClient

from app.api import main
from app.domain.firma import calcular_firma
from app.domain.modelos import Factura
from tests.fakes import RepoEnMemoria

CLAVE = "clave-api"
CUERPO = (
    b'{"transaccion":"T-9","referencia":"F-1","moneda":"USD","monto":95.20,'
    b'"estado":"aprobado","fecha":"2026-11-25"}'
)


@pytest.fixture
def cliente(monkeypatch):
    from decimal import Decimal

    monkeypatch.setenv("WEBHOOK_SECRET", CLAVE)
    repo = RepoEnMemoria([Factura("F-1", "", "", "", "USD", Decimal("95.20"), "")])
    main.app.dependency_overrides[main.obtener_repo_avisos] = lambda: repo
    yield TestClient(main.app), repo
    main.app.dependency_overrides.clear()


def firmar(cuerpo=CUERPO):
    return {"X-Firma": calcular_firma(CLAVE.encode(), cuerpo), "Content-Type": "application/json"}


def test_aceptado_200_con_asiento_y_estado(cliente):
    c, _ = cliente
    r = c.post("/avisos", content=CUERPO, headers=firmar())
    j = r.json()
    assert r.status_code == 200 and j["resultado"] == "aceptado"
    assert j["factura"] == {
        "factura": "F-1",
        "estado": "Pagada",
        "cobrado": "95.20",
        "saldo": "0.00",
    }
    assert j["asiento"]["lineas"][0] == {
        "cuenta": "Bancos / pasarela",
        "debe": "95.20",
        "haber": "0.00",
    }


def test_duplicado_409(cliente):
    c, _ = cliente
    c.post("/avisos", content=CUERPO, headers=firmar())
    r = c.post("/avisos", content=CUERPO, headers=firmar())
    assert r.status_code == 409 and r.json()["resultado"] == "duplicado"


def test_firma_invalida_401_y_sin_firma_401(cliente):
    c, repo = cliente
    r = c.post("/avisos", content=CUERPO, headers={"X-Firma": "00" * 32})
    assert r.status_code == 401 and r.json() == {
        "resultado": "rechazado",
        "motivo": "firma inválida",
    }
    assert c.post("/avisos", content=CUERPO).status_code == 401 and repo.pagos == []


def test_cuerpo_crudo_con_espacios_se_firma_tal_cual(cliente):
    c, _ = cliente
    con_espacios = (
        b'{ "transaccion" : "T-9", "referencia":"F-1",  "moneda":"USD",'
        b' "monto": 95.20, "estado":"aprobado" }\n'
    )
    r = c.post("/avisos", content=con_espacios, headers=firmar(con_espacios))
    assert r.status_code == 200


def test_rechazo_de_contenido_422_y_tamano_413(cliente, monkeypatch):
    c, _ = cliente
    malo = b'{"transaccion":"T"}'
    assert c.post("/avisos", content=malo, headers=firmar(malo)).status_code == 422
    monkeypatch.setenv("MAX_AVISO_BYTES", "50")
    assert c.post("/avisos", content=CUERPO, headers=firmar()).status_code == 413


def test_listar_avisos(cliente):
    c, _ = cliente
    c.post("/avisos", content=CUERPO, headers=firmar())
    c.post("/avisos", content=CUERPO, headers=firmar())
    assert [a["resultado"] for a in c.get("/avisos").json()] == ["duplicado", "aceptado"]
