from decimal import Decimal as D

from app.domain.conciliacion import conciliar, estado_factura
from app.domain.modelos import EstadoFactura as E
from app.domain.modelos import EstadoPago, Factura, Pago


def fac(id_, monto, moneda="USD"):
    return Factura(id_, "", "", "", moneda, D(monto), "")


def pago(tx, ref, monto, estado=EstadoPago.APROBADO, moneda="USD", com="0"):
    return Pago(tx, "", ref, moneda, D(monto), estado, D(com))


def estado_de(resultado, id_):
    return next(r for r in resultado.facturas if r.factura.factura == id_)


def test_pagada_parcial_pendiente_exceso():  # US1-AC1..AC4
    r = conciliar(
        [fac("A", 100), fac("B", 100), fac("C", 100), fac("D", 100)],
        [pago("1", "A", 100), pago("2", "B", 40), pago("3", "D", 70), pago("4", "D", 50)],
    )
    assert [x.estado for x in r.facturas] == [E.PAGADA, E.PARCIAL, E.PENDIENTE, E.EXCESO]
    assert estado_de(r, "B").saldo == 60 and estado_de(r, "D").saldo == 0


def test_rechazado_no_cuenta():
    assert (
        estado_de(
            conciliar([fac("A", 100)], [pago("1", "A", 100, EstadoPago.RECHAZADO)]), "A"
        ).estado
        == E.PENDIENTE
    )


def test_moneda_distinta_observada_y_no_aplica():  # US1-AC5
    r = conciliar([fac("A", 100, "PEN")], [pago("1", "A", 100, moneda="USD", com="3")])
    x = estado_de(r, "A")
    assert (
        x.estado == E.OBSERVADA and x.cobrado == 0 and x.comisiones == 0 and "USD" in x.motivos[0]
    )


def test_reembolso_resta():  # US1-AC6
    r = conciliar(
        [fac("A", 100)], [pago("1", "A", 100, com="3"), pago("2", "A", -100, EstadoPago.REEMBOLSO)]
    )
    x = estado_de(r, "A")
    assert x.estado == E.PENDIENTE and x.cobrado == 0 and x.saldo == 100 and x.comisiones == 3


def test_reembolso_mayor_al_cobrado_observada():
    r = conciliar([fac("A", 100)], [pago("1", "A", 50), pago("2", "A", -80, EstadoPago.REEMBOLSO)])
    assert estado_de(r, "A").estado == E.OBSERVADA


def test_transaccion_repetida_cuenta_una_vez():  # US1-AC7
    r = conciliar([fac("A", 100)], [pago("1", "A", 100, com="3"), pago("1", "A", 100, com="3")])
    x = estado_de(r, "A")
    assert x.estado == E.PAGADA and x.cobrado == 100 and x.comisiones == 3


def test_mismo_id_con_datos_distintos_observada():
    r = conciliar([fac("A", 100)], [pago("1", "A", 100), pago("1", "A", 90)])
    x = estado_de(r, "A")
    assert x.estado == E.OBSERVADA and x.cobrado == 100


def test_ids_distintos_mismo_importe_son_exceso():
    r = conciliar([fac("A", 100)], [pago("1", "A", 100), pago("2", "A", 100)])
    assert estado_de(r, "A").estado == E.EXCESO


def test_pago_sin_factura_no_afecta_totales():  # US1-AC8
    r = conciliar([fac("A", 100)], [pago("1", "ZZ", 999, com="9")])
    assert [p.transaccion for p in r.pagos_sin_factura] == ["1"] and r.totales["USD"].cobrado == 0


def test_factura_repetida_y_monto_invalido_observadas():
    r = conciliar([fac("A", 100), fac("A", 100), fac("B", 0)], [])
    assert len(r.facturas) == 2 and all(x.estado == E.OBSERVADA for x in r.facturas)


def test_observada_prevalece_sobre_exceso():
    assert estado_factura(D(10), D(20), ["x"]) == E.OBSERVADA


def test_totales_por_moneda_sin_mezclar_y_saldo_no_negativo():  # US2
    r = conciliar(
        [fac("A", 100), fac("B", 50, "PEN"), fac("C", 100)],
        [
            pago("1", "A", 100, com="2"),
            pago("2", "B", 80, moneda="PEN", com="4"),
            pago("3", "C", 30),
        ],
    )
    assert r.totales["USD"].cobrado == 130 and r.totales["USD"].saldo == 70
    assert (
        r.totales["PEN"].cobrado == 80
        and r.totales["PEN"].saldo == 0
        and r.totales["PEN"].comisiones == 4
    )
