from fastapi.testclient import TestClient

from app.api import main


def test_descarga_de_muestras(monkeypatch):
    monkeypatch.setenv("SAMPLES_DIR", "samples")
    cliente = TestClient(main.app)
    for nombre in ("facturas.csv", "pagos.csv"):
        r = cliente.get(f"/muestra/{nombre}")
        assert r.status_code == 200
        assert "attachment" in r.headers["content-disposition"]
    assert cliente.get("/muestra/aviso1.json").status_code == 200
    assert len(cliente.get("/muestra/aviso1.firma").text) == 64
    assert cliente.get("/muestra/../README.md").status_code == 404
    assert cliente.get("/muestra/avisos.md").status_code == 404
