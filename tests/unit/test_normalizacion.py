from decimal import Decimal

import pytest

from app.domain.normalizacion import (
    normalizar_estado,
    normalizar_moneda,
    normalizar_referencia,
    parsear_monto,
)


def test_referencia_sin_espacios_y_en_mayusculas():
    assert normalizar_referencia(" pe-f001-0333 ") == "PE-F001-0333"


def test_moneda_y_estado():
    assert normalizar_moneda(" usd ") == "USD"
    assert normalizar_estado(" Aprobado ") == "aprobado"


@pytest.mark.parametrize("texto", ["1150", "1150.0", "1150.00"])
def test_monto_equivalente(texto):
    assert parsear_monto(texto) == Decimal("1150")


@pytest.mark.parametrize("texto", ["abc", "", "NaN", "Infinity", "1,5"])
def test_monto_invalido(texto):
    with pytest.raises(ValueError):
        parsear_monto(texto)
