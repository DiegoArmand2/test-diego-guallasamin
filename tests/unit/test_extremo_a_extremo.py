from decimal import Decimal as D
from pathlib import Path

from app.application.conciliar import conciliar_archivos
from app.application.exportar import exportar_csv

RAIZ = Path(__file__).resolve().parents[2]


def correr(carpeta, f, p):
    return conciliar_archivos((RAIZ / carpeta / f).read_bytes(), (RAIZ / carpeta / p).read_bytes())


def test_muestra_del_enunciado():
    r = correr("samples", "facturas.csv", "pagos.csv")
    est = {
        x.factura.factura: (x.estado.value, x.cobrado, x.saldo, x.comisiones) for x in r.facturas
    }
    assert est["EC-001-001-000101"] == ("Pendiente", 0, D(1150), D("34.50"))
    assert est["CO-FE-2045"] == ("Pagada", 3850000, 0, 115500)
    assert est["CO-FE-2046"][0] == "Pago en exceso"
    assert est["PE-F001-0332"][0] == "Observada" and est["PE-F001-0333"][0] == "Pagada"
    assert [p.transaccion for p in r.pagos_sin_factura] == ["TX-90010"]
    t = r.totales
    assert (t["USD"].cobrado, t["USD"].comisiones, t["USD"].saldo) == (
        D("480.50"),
        D("48.92"),
        D("3545.20"),
    )
    assert (t["COP"].cobrado, t["COP"].comisiones, t["COP"].saldo) == (28650000, 859500, 760000)
    assert (t["PEN"].cobrado, t["PEN"].comisiones, t["PEN"].saldo) == (14900, 447, D("1890.40"))


def test_archivos_distintos_a_los_del_enunciado():
    r = correr("tests/datos", "facturas_otras.csv", "pagos_otros.csv")
    est = {x.factura.factura: x.estado.value for x in r.facturas}
    assert est == {
        "MX-A-1": "Pagada",
        "MX-A-2": "Pago parcial",
        "MX-A-3": "Pago en exceso",
        "CL-B-1": "Pagada",
        "CL-B-2": "Observada",
    }
    assert [p.transaccion for p in r.pagos_sin_factura] == ["T-7"]
    assert len(r.filas_invalidas) == 2 and {f.linea for f in r.filas_invalidas} == {11, 12}
    assert r.totales["MXN"].cobrado == D("1650.25") and r.totales["CLP"].comisiones == 27000


def test_exportacion_con_tildes_y_secciones():
    texto = exportar_csv(correr("samples", "facturas.csv", "pagos.csv"))
    assert texto.startswith("﻿# FACTURAS") and "Lácteos del Valle Cía. Ltda." in texto
    assert "# PAGOS SIN FACTURA" in texto and "# TOTALES POR MONEDA" in texto
