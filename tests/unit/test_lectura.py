import pytest

from app.domain.lectura import ColumnasFaltantes, leer_facturas, leer_pagos

CAB_P = "transaccion,fecha,referencia,moneda,monto,estado,comision\n"


def test_bom_y_filas_en_blanco():
    datos = "﻿factura,moneda,monto\nA-1,usd,10\n\n   ,,\nA-2,USD,20\n".encode()
    facturas, invalidas = leer_facturas(datos)
    assert [f.factura for f in facturas] == ["A-1", "A-2"] and not invalidas


@pytest.mark.parametrize(
    "fila,motivo",
    [
        ("T1,2026-01-01,A,USD,abc,aprobado,1", "monto"),
        ("T1,2026-01-01,A,,10,aprobado,1", "moneda"),
        ("T1,2026-01-01,A,USD,10,pendiente,1", "estado"),
        ("T1,2026-01-01,A,USD,-5,aprobado,1", "mayor a 0"),
        ("T1,2026-01-01,A,USD,10,aprobado,-1", "comisión"),
        (",2026-01-01,A,USD,10,aprobado,1", "transacción"),
    ],
)
def test_pago_invalido_se_reporta_con_linea(fila, motivo):
    pagos, invalidas = leer_pagos((CAB_P + fila + "\n").encode())
    assert not pagos and invalidas[0].linea == 2 and motivo in invalidas[0].motivo


def test_columnas_faltantes():
    with pytest.raises(ColumnasFaltantes) as e:
        leer_facturas(b"factura,empresa\nA,B\n")
    assert e.value.columnas == ["moneda", "monto"]


def test_solo_encabezado():
    assert leer_pagos(CAB_P.encode()) == ([], [])


def test_comision_vacia_es_cero():
    pagos, _ = leer_pagos((CAB_P + "T1,2026-01-01,A,USD,10,aprobado,\n").encode())
    assert pagos[0].comision == 0
