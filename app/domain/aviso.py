"""Aviso de pago de la pasarela: lectura y validación del JSON (con Decimal, nunca float)."""

import json
from dataclasses import dataclass
from decimal import Decimal

from app.domain.modelos import EstadoPago
from app.domain.normalizacion import (
    moneda_valida,
    normalizar_estado,
    normalizar_moneda,
    normalizar_referencia,
    parsear_monto,
)

CAMPOS_OBLIGATORIOS = ("transaccion", "referencia", "moneda", "monto", "estado")


class AvisoInvalido(ValueError):
    """El aviso está bien firmado pero su contenido no es utilizable."""


@dataclass(frozen=True)
class AvisoPago:
    transaccion: str
    referencia: str
    moneda: str
    monto: Decimal
    estado: EstadoPago
    fecha: str


def _texto(datos: dict, campo: str) -> str:
    valor = datos[campo]
    if not isinstance(valor, str):
        raise AvisoInvalido(f"el campo {campo!r} debe ser texto")
    return valor


def _monto(valor: object) -> Decimal:
    if isinstance(valor, bool) or not isinstance(valor, int | Decimal | str):
        raise AvisoInvalido("el campo 'monto' debe ser numérico")
    try:
        return parsear_monto(str(valor))
    except ValueError as error:
        raise AvisoInvalido(str(error)) from None


def parsear_aviso(cuerpo: bytes) -> AvisoPago:
    try:
        datos = json.loads(cuerpo.decode("utf-8"), parse_float=Decimal)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AvisoInvalido("el cuerpo no es un JSON válido") from None
    if not isinstance(datos, dict):
        raise AvisoInvalido("el cuerpo debe ser un objeto JSON")
    faltan = [c for c in CAMPOS_OBLIGATORIOS if c not in datos]
    if faltan:
        raise AvisoInvalido(f"faltan campos: {', '.join(faltan)}")
    transaccion = _texto(datos, "transaccion").strip()
    if not transaccion:
        raise AvisoInvalido("el campo 'transaccion' está vacío")
    moneda = normalizar_moneda(_texto(datos, "moneda"))
    if not moneda_valida(moneda):
        raise AvisoInvalido(f"moneda inválida: {datos['moneda']!r}")
    try:
        estado = EstadoPago(normalizar_estado(_texto(datos, "estado")))
    except ValueError:
        raise AvisoInvalido(f"estado desconocido: {datos['estado']!r}") from None
    monto = _monto(datos["monto"])
    if estado is EstadoPago.APROBADO and monto <= 0:
        raise AvisoInvalido("un pago aprobado debe tener monto mayor a 0")
    if estado is EstadoPago.REEMBOLSO and monto == 0:
        raise AvisoInvalido("un reembolso no puede tener monto 0")
    referencia = normalizar_referencia(_texto(datos, "referencia"))
    if not referencia:
        raise AvisoInvalido("el campo 'referencia' está vacío")
    fecha = datos.get("fecha", "")
    return AvisoPago(transaccion, referencia, moneda, monto, estado, str(fecha))
