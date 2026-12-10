import json
from decimal import Decimal as D

import pytest

from app.application.recibir_aviso import Cuentas, recibir_aviso
from app.domain.firma import calcular_firma
from app.domain.modelos import CausaRechazo as C
from app.domain.modelos import EstadoPago, Factura, Pago
from app.domain.modelos import ResultadoAviso as R
from tests.fakes import RepoEnMemoria

CLAVE = b"clave-de-prueba"
CUENTAS = Cuentas("Bancos", "CxC")
MAXIMO = 4096


def factura(id_, monto, moneda="USD"):
    return Factura(id_, "", "", "", moneda, D(monto), "")


def aviso(tx="T-1", ref="F-1", monto=100, moneda="USD", estado="aprobado"):
    return json.dumps(
        {"transaccion": tx, "referencia": ref, "moneda": moneda, "monto": monto, "estado": estado},
        separators=(",", ":"),
    ).encode()


def enviar(repo, cuerpo, firma="auto", clave=CLAVE):
    if firma == "auto":
        firma = calcular_firma(clave, cuerpo)
    return recibir_aviso(repo.sesion, CLAVE, CUENTAS, cuerpo, firma, MAXIMO)


@pytest.fixture
def repo():
    return RepoEnMemoria([factura("F-1", 100), factura("F-2", 1000), factura("F-PEN", 50, "PEN")])


def test_aceptado_pagada_con_asiento(repo):  # US1-AC1
    r = enviar(repo, aviso(monto=100))
    assert r.resultado is R.ACEPTADO and r.factura.estado.value == "Pagada"
    assert r.asiento.lineas[0].debe == 100 and r.asiento.lineas[1].haber == 100
    assert [a.resultado for a in repo.avisos] == [R.ACEPTADO]
    assert repo.avisos[0].estado_factura == "Pagada" and len(repo.pagos) == 1


def test_parcial_y_exceso(repo):  # US1-AC2, AC3
    assert enviar(repo, aviso("T-1", "F-2", 400)).factura.estado.value == "Pago parcial"
    r = enviar(repo, aviso("T-2", "F-2", 900))
    assert r.factura.estado.value == "Pago en exceso" and r.factura.saldo == 0


def test_estado_coherente_con_pagos_ya_cargados(repo):  # US1-AC4
    repo.pagos.append(Pago("T-0", "", "F-2", "USD", D(300), EstadoPago.APROBADO, D(0)))
    r = enviar(repo, aviso("T-1", "F-2", 200))
    assert r.factura.cobrado == 500 and r.factura.estado.value == "Pago parcial"


def test_referencia_se_normaliza(repo):
    assert enviar(repo, aviso(ref=" f-1 ")).resultado is R.ACEPTADO


def test_firma_invalida_no_tiene_efecto_y_no_consume_la_transaccion(repo):  # US2-AC1, AC3
    cuerpo = aviso()
    r = enviar(repo, cuerpo, firma="0" * 64)
    assert (r.resultado, r.causa) == (R.RECHAZADO, C.FIRMA)
    assert repo.pagos == [] and [a.resultado for a in repo.avisos] == [R.RECHAZADO]
    assert repo.avisos[0].transaccion is None
    assert enviar(repo, cuerpo).resultado is R.ACEPTADO


@pytest.mark.parametrize("firma", [None, "", "no-hex", "ñ"])
def test_sin_firma_o_mal_formada(repo, firma):  # US2-AC2
    assert enviar(repo, aviso(), firma=firma).causa is C.FIRMA and repo.pagos == []


def test_firma_con_otra_clave_y_cuerpo_alterado(repo):
    assert enviar(repo, aviso(), clave=b"otra").causa is C.FIRMA
    firmado = aviso(monto=100)
    assert enviar(repo, firmado + b" ", firma=calcular_firma(CLAVE, firmado)).causa is C.FIRMA


def test_duplicado_por_aviso_previo(repo):  # US3-AC1
    cuerpo = aviso()
    enviar(repo, cuerpo)
    r = enviar(repo, cuerpo)
    assert r.resultado is R.DUPLICADO and len(repo.pagos) == 1
    assert [a.resultado for a in repo.avisos] == [R.ACEPTADO, R.DUPLICADO]


def test_duplicado_por_pago_ya_cargado_por_csv(repo):  # US3-AC3
    repo.pagos.append(Pago("TX-90001", "", "F-1", "USD", D(100), EstadoPago.APROBADO, D(0)))
    assert enviar(repo, aviso("TX-90001")).resultado is R.DUPLICADO
    assert enviar(repo, aviso("TX-90001", ref="NO-EXISTE")).resultado is R.DUPLICADO


def test_registro_de_los_tres_avisos(repo):  # US4-AC1, AC2
    a1 = aviso("T-1", "F-1", 100)
    enviar(repo, a1)
    enviar(repo, a1)
    enviar(repo, aviso("T-2", "F-2", 76000), firma="1" * 64)
    assert [(a.resultado, a.motivo) for a in repo.avisos] == [
        (R.ACEPTADO, None),
        (R.DUPLICADO, "transacción ya procesada"),
        (R.RECHAZADO, "firma inválida"),
    ]
    assert [p.transaccion for p in repo.pagos] == ["T-1"]


def test_factura_no_encontrada_no_consume_la_transaccion(repo):  # US5-AC1
    r = enviar(repo, aviso(ref="NO-EXISTE"))
    assert (r.resultado, r.causa, r.motivo) == (R.RECHAZADO, C.NEGOCIO, "factura no encontrada")
    assert repo.pagos == [] and enviar(repo, aviso()).resultado is R.ACEPTADO


def test_moneda_distinta_rechazada(repo):  # US5-AC2
    r = enviar(repo, aviso(ref="F-PEN", moneda="USD"))
    assert r.causa is C.NEGOCIO and "moneda distinta" in r.motivo and repo.pagos == []


@pytest.mark.parametrize("cuerpo", [b"basura", b'{"transaccion":"T"}', aviso(monto="abc")])
def test_contenido_invalido_firmado(repo, cuerpo):  # US5-AC3
    r = enviar(repo, cuerpo)
    assert r.causa is C.CONTENIDO and r.motivo.startswith("aviso inválido") and repo.pagos == []


def test_estado_rechazado_se_acepta_sin_asiento_ni_cambio(repo):  # US5-AC4
    r = enviar(repo, aviso(estado="rechazado"))
    assert r.resultado is R.ACEPTADO and r.asiento is None
    assert r.factura.estado.value == "Pendiente" and r.factura.cobrado == 0


def test_reembolso_resta_y_asiento_inverso(repo):  # US5-AC5
    enviar(repo, aviso("T-1", "F-1", 100))
    r = enviar(repo, aviso("T-2", "F-1", -40, estado="reembolso"))
    assert r.factura.cobrado == 60 and r.factura.estado.value == "Pago parcial"
    assert r.asiento.lineas[0].cuenta == "CxC" and r.asiento.lineas[0].debe == 40


def test_aviso_demasiado_grande(repo):
    cuerpo = b"x" * (MAXIMO + 1)
    r = enviar(repo, cuerpo)
    assert r.causa is C.TAMANO and len(repo.avisos[0].cuerpo) == MAXIMO


def test_una_falla_a_mitad_no_deja_pago_sin_aviso(repo):
    class Falla(RepoEnMemoria):
        def guardar_aviso(self, registro):
            raise RuntimeError("base caída")

    r2 = Falla([factura("F-1", 100)])
    with pytest.raises(RuntimeError):
        enviar(r2, aviso())
