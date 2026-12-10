"""Sesión transaccional de PostgreSQL para los avisos (consultas parametrizadas)."""

from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.application.recibir_aviso import RegistroAviso
from app.domain.modelos import EstadoPago, Factura, Pago

MAX_CUERPO_GUARDADO = 4000  # el aviso puede venir de un emisor no autenticado: se guarda truncado
MAX_FIRMA_GUARDADA = 200


class SesionPostgres:
    def __init__(self, conexion):
        self._c = conexion

    def pago_existe(self, transaccion: str) -> bool:
        fila = self._c.execute(
            "SELECT 1 FROM pago WHERE transaccion = %s", (transaccion,)
        ).fetchone()
        return fila is not None

    def factura_bloqueada(self, referencia: str) -> Factura | None:
        # FOR UPDATE: los avisos de una misma factura se atienden de uno en uno
        fila = self._c.execute(
            "SELECT factura, empresa, pais, cliente, moneda, monto, fecha_emision"
            " FROM factura WHERE factura = %s FOR UPDATE",
            (referencia,),
        ).fetchone()
        return Factura(*fila) if fila else None

    def insertar_pago(self, pago: Pago) -> bool:
        fila = self._c.execute(
            "INSERT INTO pago (transaccion, fecha, referencia, moneda, monto, estado, comision,"
            " origen)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, 'aviso')"
            " ON CONFLICT (transaccion) DO NOTHING RETURNING id",
            (
                pago.transaccion,
                pago.fecha,
                pago.referencia,
                pago.moneda,
                pago.monto,
                pago.estado.value,
                pago.comision,
            ),
        ).fetchone()
        return fila is not None

    def pagos_de(self, referencia: str) -> list[Pago]:
        filas = self._c.execute(
            "SELECT transaccion, fecha, referencia, moneda, monto, estado, comision"
            " FROM pago WHERE referencia = %s ORDER BY id",
            (referencia,),
        ).fetchall()
        return [
            Pago(t, f, r, m, Decimal(mo), EstadoPago(e), Decimal(c))
            for t, f, r, m, mo, e, c in filas
        ]

    def guardar_aviso(self, registro: RegistroAviso) -> None:
        self._c.execute(
            "INSERT INTO aviso (cuerpo, firma, transaccion, resultado, motivo, asiento,"
            " estado_factura)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                registro.cuerpo.decode("utf-8", errors="replace")[:MAX_CUERPO_GUARDADO],
                registro.firma[:MAX_FIRMA_GUARDADA],
                registro.transaccion,
                registro.resultado.value,
                registro.motivo,
                Jsonb(registro.asiento) if registro.asiento else None,
                registro.estado_factura,
            ),
        )


class RepositorioAvisos:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    @contextmanager
    def sesion(self) -> Iterator[SesionPostgres]:
        # Una conexión del pool = una transacción: confirma al salir bien, revierte con excepción.
        with self._pool.connection() as conexion:
            yield SesionPostgres(conexion)

    def listar(self, limite: int = 100) -> list[dict]:
        with self._pool.connection() as conexion:
            filas = conexion.execute(
                "SELECT id, recibido_en, transaccion, resultado, motivo, asiento, estado_factura"
                " FROM aviso ORDER BY id DESC LIMIT %s",
                (limite,),
            ).fetchall()
        return [
            {
                "id": i,
                "recibido_en": r.isoformat(),
                "transaccion": t,
                "resultado": res,
                "motivo": m,
                "asiento": a,
                "estado_factura": e,
            }
            for i, r, t, res, m, a, e in filas
        ]
