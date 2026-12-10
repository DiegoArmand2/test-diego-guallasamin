import pytest

from app.domain.firma import calcular_firma, firma_valida

CLAVE = b"sudcorp-prueba-2026"  # clave ficticia del enunciado (solo en pruebas)
AVISO_1 = (
    b'{"transaccion":"TX-90013","referencia":"EC-001-001-000104","moneda":"USD",'
    b'"monto":95.20,"estado":"aprobado","fecha":"2026-11-25"}'
)
FIRMA_1 = "a8e551e20f83ae7355dda46020063f2bd25b8f89227ff51ca001c8a7f6d89c30"
AVISO_3 = (
    b'{"transaccion":"TX-90014","referencia":"CO-FE-2047","moneda":"COP",'
    b'"monto":76000,"estado":"aprobado","fecha":"2026-11-26"}'
)
FIRMA_3 = "f8013a32cf5950d670224038755a7aa776ab9dfb526c30b54e828ec0467caaf5"


def test_aviso_1_del_enunciado_es_valido():
    assert firma_valida(CLAVE, AVISO_1, FIRMA_1)


def test_aviso_3_del_enunciado_no_coincide_con_su_cuerpo():
    assert not firma_valida(CLAVE, AVISO_3, FIRMA_3)


def test_la_firma_del_aviso_3_corresponde_a_monto_760000():
    original = AVISO_3.replace(b'"monto":76000', b'"monto":760000')
    assert firma_valida(CLAVE, original, FIRMA_3)


@pytest.mark.parametrize(
    "cuerpo,clave,firma",
    [
        (AVISO_1 + b" ", CLAVE, FIRMA_1),  # espacio extra
        (AVISO_1.replace(b'"moneda":"USD",', b"") + b"", CLAVE, FIRMA_1),  # campo quitado
        (AVISO_1, b"otra-clave", FIRMA_1),
        (AVISO_1, CLAVE, ""),
        (AVISO_1, CLAVE, None),
        (AVISO_1, CLAVE, FIRMA_1[:-2]),  # truncada
        (AVISO_1, CLAVE, "zz" * 32),  # no hexadecimal
        (AVISO_1, CLAVE, "ñ" * 64),  # no ASCII: no debe lanzar excepción
        (b"", CLAVE, FIRMA_1),
        (AVISO_1, CLAVE, FIRMA_1 + FIRMA_1),
    ],
)
def test_variantes_invalidas(cuerpo, clave, firma):
    assert not firma_valida(clave, cuerpo, firma)


def test_acepta_hex_en_mayusculas_y_espacios_de_borde():
    assert firma_valida(CLAVE, AVISO_1, f"  {FIRMA_1.upper()} ")


def test_reordenar_el_json_rompe_la_firma():
    reordenado = (
        b'{"referencia":"EC-001-001-000104","transaccion":"TX-90013","moneda":"USD",'
        b'"monto":95.20,"estado":"aprobado","fecha":"2026-11-25"}'
    )
    assert not firma_valida(CLAVE, reordenado, FIRMA_1)
    assert calcular_firma(CLAVE, AVISO_1) == FIRMA_1
