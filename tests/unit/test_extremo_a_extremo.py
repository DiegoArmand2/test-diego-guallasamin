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


def test_pagos_de_avisos_se_suman_y_no_se_cuentan_dos_veces():
    from app.domain.modelos import EstadoPago, Pago

    aviso = Pago("TX-90013", "", "EC-001-001-000104", "USD", D("95.20"), EstadoPago.APROBADO, D(0))
    repetido = Pago(
        "TX-90001",
        "2026-11-04",
        "EC-001-001-000101",
        "USD",
        D("1150.00"),
        EstadoPago.APROBADO,
        D("34.50"),
    )
    pedidas = []

    def de_avisos(referencias):
        pedidas.append(referencias)
        return [aviso, repetido]  # TX-90001 ya viene en pagos.csv: idéntico, cuenta una vez

    r = conciliar_archivos(
        (RAIZ / "samples/facturas.csv").read_bytes(),
        (RAIZ / "samples/pagos.csv").read_bytes(),
        de_avisos,
    )
    est = {x.factura.factura: x.estado.value for x in r.facturas}
    assert est["EC-001-001-000104"] == "Pagada" and est["EC-001-001-000101"] == "Pendiente"
    assert len(pedidas[0]) == 10 and r.totales["USD"].saldo == D("3450.00")


def test_exportacion_repite_todos_los_resultados():  # US3-AC1
    import csv
    import io

    r = correr("samples", "facturas.csv", "pagos.csv")
    filas = list(csv.reader(io.StringIO(exportar_csv(r).lstrip("﻿"))))
    secciones = {}
    actual = None
    for fila in filas:
        if fila and fila[0].startswith("# "):
            actual, secciones[actual] = fila[0], []
        elif fila and actual:
            secciones[actual].append(fila)
    facturas = secciones["# FACTURAS"][1:]  # sin cabecera
    assert len(facturas) == len(r.facturas) == 10
    assert len(secciones["# PAGOS SIN FACTURA"][1:]) == len(r.pagos_sin_factura) == 1
    assert {f[0]: f[6] for f in facturas}["CO-FE-2046"] == "Pago en exceso"
    totales = {f[0]: f[1:] for f in secciones["# TOTALES POR MONEDA"][1:]}
    assert totales["USD"] == ["480.50", "48.92", "3545.20"]
