from decimal import Decimal as D

from app.domain.asiento import generar_asiento
from app.domain.aviso import AvisoPago
from app.domain.modelos import EstadoPago


def aviso(estado, monto="95.20"):
    return AvisoPago("T", "R", "USD", D(monto), estado, "")


def test_cobro_balanceado():
    a = generar_asiento(aviso(EstadoPago.APROBADO), "Bancos", "CxC")
    assert [(li.cuenta, li.debe, li.haber) for li in a.lineas] == [
        ("Bancos", D("95.20"), 0),
        ("CxC", 0, D("95.20")),
    ]
    assert sum(li.debe for li in a.lineas) == sum(li.haber for li in a.lineas)


def test_reembolso_es_el_inverso():
    a = generar_asiento(aviso(EstadoPago.REEMBOLSO, "-95.20"), "Bancos", "CxC")
    assert [(li.cuenta, li.debe, li.haber) for li in a.lineas] == [
        ("CxC", D("95.20"), 0),
        ("Bancos", 0, D("95.20")),
    ]


def test_rechazado_no_genera_asiento():
    assert generar_asiento(aviso(EstadoPago.RECHAZADO), "Bancos", "CxC") is None
