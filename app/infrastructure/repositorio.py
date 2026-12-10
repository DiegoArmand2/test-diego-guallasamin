"""Acceso a datos (consultas parametrizadas); cada operación toma una conexión del pool."""

from psycopg_pool import ConnectionPool

from app.domain.modelos import Resultado


class RepositorioPostgres:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    def guardar_conciliacion(self, resultado: Resultado, resultado_csv: str) -> None:
        facturas = [
            (f.factura, f.empresa, f.pais, f.cliente, f.moneda, f.monto, f.fecha_emision)
            for f in (r.factura for r in resultado.facturas)
        ]
        pagos = [
            (p.transaccion, p.fecha, p.referencia, p.moneda, p.monto, p.estado.value, p.comision)
            for p in resultado.pagos_unicos
        ]
        # una sola transacción: la conexión confirma al salir del bloque
        with self._pool.connection() as conexion, conexion.cursor() as cur:
            cur.executemany(
                "INSERT INTO factura (factura, empresa, pais, cliente, moneda, monto,"
                " fecha_emision)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s)"
                " ON CONFLICT (factura) DO UPDATE SET empresa = EXCLUDED.empresa,"
                " pais = EXCLUDED.pais, cliente = EXCLUDED.cliente, moneda = EXCLUDED.moneda,"
                " monto = EXCLUDED.monto, fecha_emision = EXCLUDED.fecha_emision",
                facturas,
            )
            cur.executemany(
                "INSERT INTO pago (transaccion, fecha, referencia, moneda, monto, estado, comision)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (transaccion) DO NOTHING",
                pagos,
            )
            cur.execute("INSERT INTO conciliacion (resultado_csv) VALUES (%s)", (resultado_csv,))

    def ultimo_resultado_csv(self) -> str | None:
        with self._pool.connection() as conexion, conexion.cursor() as cur:
            cur.execute("SELECT resultado_csv FROM conciliacion ORDER BY id DESC LIMIT 1")
            fila = cur.fetchone()
        return fila[0] if fila else None

    def comprobar(self) -> None:
        with self._pool.connection() as conexion:
            conexion.execute("SELECT 1")
