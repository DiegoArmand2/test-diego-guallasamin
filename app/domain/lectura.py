"""Lectura de facturas.csv y pagos.csv: filas válidas + filas inválidas con línea y motivo."""

import csv
import io
from collections.abc import Callable
from typing import TypeVar

from app.domain.modelos import EstadoPago, Factura, FilaInvalida, Pago
from app.domain.normalizacion import (
    moneda_valida,
    normalizar_estado,
    normalizar_moneda,
    normalizar_referencia,
    parsear_monto,
)

T = TypeVar("T")

COLUMNAS_FACTURAS = ("factura", "moneda", "monto")
COLUMNAS_PAGOS = ("transaccion", "referencia", "moneda", "monto", "estado")


class ColumnasFaltantes(ValueError):
    def __init__(self, archivo: str, columnas: list[str]):
        self.archivo = archivo
        self.columnas = columnas
        super().__init__(f"Faltan columnas en {archivo}: {', '.join(columnas)}")


def _decodificar(contenido: bytes) -> str:
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenido.decode("cp1252")


def _leer(
    contenido: bytes,
    archivo: str,
    obligatorias: tuple[str, ...],
    construir: Callable[[dict[str, str]], T],
) -> tuple[list[T], list[FilaInvalida]]:
    lector = csv.reader(io.StringIO(_decodificar(contenido), newline=""))
    cabecera = next(lector, None)
    columnas = [c.strip().lower() for c in cabecera or []]
    faltantes = [c for c in obligatorias if c not in columnas]
    if faltantes:
        raise ColumnasFaltantes(archivo, faltantes)
    filas: list[T] = []
    invalidas: list[FilaInvalida] = []
    for celdas in lector:
        if not any(c.strip() for c in celdas):
            continue  # fila en blanco
        fila = {
            col: (celdas[i].strip() if i < len(celdas) else "") for i, col in enumerate(columnas)
        }
        try:
            filas.append(construir(fila))
        except ValueError as error:
            invalidas.append(FilaInvalida(archivo, lector.line_num, str(error)))
    return filas, invalidas


def _factura(fila: dict[str, str]) -> Factura:
    identificador = normalizar_referencia(fila["factura"])
    if not identificador:
        raise ValueError("factura sin identificador")
    moneda = normalizar_moneda(fila["moneda"])
    if not moneda_valida(moneda):
        raise ValueError(f"moneda inválida: {fila['moneda']!r}")
    return Factura(
        factura=identificador,
        empresa=fila.get("empresa", ""),
        pais=fila.get("pais", ""),
        cliente=fila.get("cliente", ""),
        moneda=moneda,
        monto=parsear_monto(fila["monto"]),
        fecha_emision=fila.get("fecha_emision", ""),
    )


def _pago(fila: dict[str, str]) -> Pago:
    transaccion = fila["transaccion"].strip()
    if not transaccion:
        raise ValueError("pago sin transacción")
    moneda = normalizar_moneda(fila["moneda"])
    if not moneda_valida(moneda):
        raise ValueError(f"moneda inválida: {fila['moneda']!r}")
    try:
        estado = EstadoPago(normalizar_estado(fila["estado"]))
    except ValueError:
        raise ValueError(f"estado desconocido: {fila['estado']!r}") from None
    monto = parsear_monto(fila["monto"])
    if estado is EstadoPago.APROBADO and monto <= 0:
        raise ValueError("un pago aprobado debe tener monto mayor a 0")
    if estado is EstadoPago.REEMBOLSO and monto == 0:
        raise ValueError("un reembolso no puede tener monto 0")
    comision = parsear_monto(fila.get("comision") or "0")
    if comision < 0:
        raise ValueError("comisión negativa")
    referencia = normalizar_referencia(fila["referencia"])
    return Pago(transaccion, fila.get("fecha", ""), referencia, moneda, monto, estado, comision)


def leer_facturas(
    contenido: bytes, archivo: str = "facturas.csv"
) -> tuple[list[Factura], list[FilaInvalida]]:
    return _leer(contenido, archivo, COLUMNAS_FACTURAS, _factura)


def leer_pagos(
    contenido: bytes, archivo: str = "pagos.csv"
) -> tuple[list[Pago], list[FilaInvalida]]:
    return _leer(contenido, archivo, COLUMNAS_PAGOS, _pago)
