"""Normalización de valores de archivos reales (espacios, mayúsculas, decimales)."""

import re
from decimal import Decimal, InvalidOperation

_ESPACIOS = re.compile(r"\s+")
_MONEDA = re.compile(r"^[A-Z]{3}$")


def normalizar_referencia(valor: str) -> str:
    """`' pe-f001-0333 '` -> `'PE-F001-0333'` (sin espacios, en mayúsculas)."""
    return _ESPACIOS.sub("", valor or "").upper()


def normalizar_moneda(valor: str) -> str:
    return (valor or "").strip().upper()


def moneda_valida(moneda: str) -> bool:
    return bool(_MONEDA.match(moneda))


def normalizar_estado(valor: str) -> str:
    return (valor or "").strip().lower()


def parsear_monto(valor: str) -> Decimal:
    """Texto -> Decimal exacto. Lanza ValueError si no es un número finito.

    No se aceptan separadores de miles ni coma decimal: es ambiguo y se reporta como fila inválida.
    """
    texto = (valor or "").strip()
    try:
        numero = Decimal(texto)
    except InvalidOperation:
        raise ValueError(f"monto no numérico: {valor!r}") from None
    if not numero.is_finite():
        raise ValueError(f"monto no finito: {valor!r}")
    return numero
