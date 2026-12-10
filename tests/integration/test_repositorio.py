import os
from pathlib import Path

import pytest
from psycopg_pool import ConnectionPool

from app.application.conciliar import conciliar_archivos
from app.application.exportar import exportar_csv
from app.infrastructure.repositorio import RepositorioPostgres

pytestmark = pytest.mark.integration
RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def pool():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("defina TEST_DATABASE_URL (base del docker compose)")
    p = ConnectionPool(url, min_size=1, max_size=2, open=True)
    with p.connection() as c:
        c.execute("TRUNCATE pago, factura, conciliacion")
    yield p
    p.close()


def test_guardar_dos_veces_no_duplica_pagos(pool):
    resultado = conciliar_archivos(
        (RAIZ / "samples/facturas.csv").read_bytes(), (RAIZ / "samples/pagos.csv").read_bytes()
    )
    repo = RepositorioPostgres(pool)
    for _ in range(2):
        repo.guardar_conciliacion(resultado, exportar_csv(resultado))
    with pool.connection() as c:
        assert c.execute("SELECT count(*) FROM pago").fetchone()[0] == 12  # TX-90005 una vez
        assert c.execute("SELECT count(*) FROM factura").fetchone()[0] == 10
    assert repo.ultimo_resultado_csv().startswith("﻿# FACTURAS")
