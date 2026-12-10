"""Modelos del dominio: sin dependencias de framework ni de base de datos."""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Any


class EstadoPago(StrEnum):
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"
    REEMBOLSO = "reembolso"


class EstadoFactura(StrEnum):
    PAGADA = "Pagada"
    PARCIAL = "Pago parcial"
    PENDIENTE = "Pendiente"
    EXCESO = "Pago en exceso"
    OBSERVADA = "Observada"


@dataclass(frozen=True)
class Factura:
    factura: str
    empresa: str
    pais: str
    cliente: str
    moneda: str
    monto: Decimal
    fecha_emision: str


@dataclass(frozen=True)
class Pago:
    transaccion: str
    fecha: str
    referencia: str
    moneda: str
    monto: Decimal
    estado: EstadoPago
    comision: Decimal


@dataclass(frozen=True)
class FilaInvalida:
    archivo: str
    linea: int
    motivo: str


@dataclass(frozen=True)
class ResultadoFactura:
    factura: Factura
    estado: EstadoFactura
    motivos: tuple[str, ...]
    cobrado: Decimal
    saldo: Decimal
    comisiones: Decimal


@dataclass(frozen=True)
class Totales:
    cobrado: Decimal
    comisiones: Decimal
    saldo: Decimal


@dataclass(frozen=True)
class Resultado:
    facturas: list[ResultadoFactura]
    pagos_sin_factura: list[Pago]
    filas_invalidas: list[FilaInvalida] = field(default_factory=list)
    totales: dict[str, Totales] = field(default_factory=dict)
    pagos_unicos: list[Pago] = field(default_factory=list)  # tras deduplicar; los que se persisten


class ResultadoAviso(StrEnum):
    ACEPTADO = "aceptado"
    DUPLICADO = "duplicado"
    RECHAZADO = "rechazado"


class CausaRechazo(StrEnum):
    FIRMA = "firma"
    TAMANO = "tamano"
    CONTENIDO = "contenido"
    NEGOCIO = "negocio"


@dataclass(frozen=True)
class RespuestaAviso:
    resultado: ResultadoAviso
    transaccion: str | None = None
    motivo: str | None = None
    causa: CausaRechazo | None = None
    asiento: Any = None  # Asiento | None (evita importar el módulo del asiento aquí)
    factura: ResultadoFactura | None = None
