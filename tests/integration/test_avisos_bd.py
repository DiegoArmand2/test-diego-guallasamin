"""Pruebas con la base real: duplicados tras 'reinicio' y 100 avisos simultáneos."""

import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from psycopg_pool import ConnectionPool

from app.application.recibir_aviso import Cuentas, recibir_aviso
from app.domain.firma import calcular_firma
from app.infrastructure.repositorio_avisos import RepositorioAvisos

pytestmark = pytest.mark.integration
CLAVE = b"clave-integracion"
CUENTAS = Cuentas("Bancos", "CxC")
CUERPO = (
    b'{"transaccion":"TX-INT-1","referencia":"EC-INT-1","moneda":"USD","monto":95.20,'
    b'"estado":"aprobado","fecha":"2026-11-25"}'
)


def nuevo_pool(url):
    return ConnectionPool(url, min_size=1, max_size=12, open=True)


def enviar(pool, cuerpo=CUERPO, firma=None):
    repo = RepositorioAvisos(pool)
    firma = firma or calcular_firma(CLAVE, cuerpo)
    return recibir_aviso(repo.sesion, CLAVE, CUENTAS, cuerpo, firma, 65536)


@pytest.fixture
def url():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("defina TEST_DATABASE_URL (base con db/init.sql aplicado)")
    pool = nuevo_pool(url)
    with pool.connection() as c:
        c.execute("TRUNCATE aviso, pago, factura, conciliacion")
        c.execute(
            "INSERT INTO factura (factura, moneda, monto) VALUES ('EC-INT-1', 'USD', %s)",
            (Decimal("95.20"),),
        )
    pool.close()
    return url


def contar(url, sql):
    with nuevo_pool(url) as pool, pool.connection() as c:
        return c.execute(sql).fetchone()[0]


def test_aceptado_luego_duplicado_aunque_se_reinicie(url):
    with nuevo_pool(url) as pool:
        assert enviar(pool).resultado.value == "aceptado"
    with nuevo_pool(url) as pool:  # pool nuevo = aplicación reiniciada
        assert enviar(pool).resultado.value == "duplicado"
    assert contar(url, "SELECT count(*) FROM pago") == 1
    resultados = contar(url, "SELECT string_agg(resultado, ',' ORDER BY id) FROM aviso")
    assert resultados == "aceptado,duplicado"


def test_firma_invalida_se_registra_sin_pago(url):
    with nuevo_pool(url) as pool:
        assert enviar(pool, firma="0" * 64).causa.value == "firma"
    assert contar(url, "SELECT count(*) FROM pago") == 0
    assert contar(url, "SELECT count(*) FROM aviso WHERE resultado = 'rechazado'") == 1


def test_cien_avisos_identicos_simultaneos_uno_aceptado(url):
    with nuevo_pool(url) as pool, ThreadPoolExecutor(max_workers=20) as ex:
        resultados = list(ex.map(lambda _: enviar(pool).resultado.value, range(100)))
    assert resultados.count("aceptado") == 1 and resultados.count("duplicado") == 99
    assert contar(url, "SELECT count(*) FROM pago") == 1
    assert contar(url, "SELECT count(*) FROM aviso") == 100
