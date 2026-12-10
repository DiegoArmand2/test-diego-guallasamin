"""Asiento contable que se registraría por un aviso (dos líneas, siempre balanceado)."""

from dataclasses import dataclass
from decimal import Decimal

from app.domain.aviso import AvisoPago
from app.domain.modelos import EstadoPago

CERO = Decimal("0")


@dataclass(frozen=True)
class LineaAsiento:
    cuenta: str
    debe: Decimal
    haber: Decimal


@dataclass(frozen=True)
class Asiento:
    moneda: str
    lineas: tuple[LineaAsiento, ...]

    def a_dict(self) -> dict:
        return {
            "moneda": self.moneda,
            "lineas": [
                {"cuenta": li.cuenta, "debe": f"{li.debe:.2f}", "haber": f"{li.haber:.2f}"}
                for li in self.lineas
            ],
        }


def generar_asiento(aviso: AvisoPago, cuenta_debe: str, cuenta_haber: str) -> Asiento | None:
    """Cobro: debe en la cuenta de cobro, haber en cuentas por cobrar. Reembolso: al revés.
    Un aviso `rechazado` no genera asiento."""
    monto = abs(aviso.monto)
    if aviso.estado is EstadoPago.APROBADO:
        lineas = (LineaAsiento(cuenta_debe, monto, CERO), LineaAsiento(cuenta_haber, CERO, monto))
    elif aviso.estado is EstadoPago.REEMBOLSO:
        lineas = (LineaAsiento(cuenta_haber, monto, CERO), LineaAsiento(cuenta_debe, CERO, monto))
    else:
        return None
    return Asiento(aviso.moneda, lineas)
