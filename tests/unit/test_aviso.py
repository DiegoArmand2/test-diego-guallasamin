from decimal import Decimal

import pytest

from app.domain.aviso import AvisoInvalido, parsear_aviso
from app.domain.modelos import EstadoPago

BASE = (
    '{"transaccion":"T-1","referencia":" ab-1 ","moneda":"usd","monto":95.20,'
    '"estado":"Aprobado","fecha":"2026-11-25"}'
)


def test_aviso_valido_con_decimal_exacto_y_normalizado():
    a = parsear_aviso(BASE.encode())
    assert a.monto == Decimal("95.20") and str(a.monto) == "95.20"
    assert (a.referencia, a.moneda, a.estado) == ("AB-1", "USD", EstadoPago.APROBADO)


@pytest.mark.parametrize(
    "cuerpo,texto",
    [
        (b"no es json", "JSON"),
        (b"\xff\xfe", "JSON"),
        (b"[1,2]", "objeto"),
        (b'{"transaccion":"T"}', "faltan campos"),
        (BASE.replace('"monto":95.20', '"monto":"abc"').encode(), "monto"),
        (BASE.replace('"monto":95.20', '"monto":true').encode(), "numérico"),
        (BASE.replace('"monto":95.20', '"monto":0').encode(), "mayor a 0"),
        (BASE.replace('"monto":95.20', '"monto":-5').encode(), "mayor a 0"),
        (BASE.replace("Aprobado", "pendiente").encode(), "estado"),
        (BASE.replace('"usd"', '"dolar"').encode(), "moneda"),
        (BASE.replace('"T-1"', '"  "').encode(), "vacío"),
        (BASE.replace('"T-1"', "12").encode(), "texto"),
    ],
)
def test_aviso_invalido(cuerpo, texto):
    with pytest.raises(AvisoInvalido, match=texto):
        parsear_aviso(cuerpo)


def test_monto_entero_y_reembolso_negativo():
    a = parsear_aviso(BASE.replace("95.20", "76000").encode())
    assert a.monto == 76000
    r = parsear_aviso(BASE.replace("95.20", "-10").replace("Aprobado", "reembolso").encode())
    assert r.estado is EstadoPago.REEMBOLSO and r.monto == -10
