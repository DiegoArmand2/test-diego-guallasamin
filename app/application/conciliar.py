"""Caso de uso: bytes de dos CSV -> Resultado de la conciliación."""

from collections.abc import Callable, Iterable

from app.domain.conciliacion import conciliar
from app.domain.lectura import leer_facturas, leer_pagos
from app.domain.modelos import Pago, Resultado

# Busca, por referencia de factura, los pagos que llegaron por aviso (Parte 2).
PagosDeAvisos = Callable[[Iterable[str]], list[Pago]]


def conciliar_archivos(
    facturas_csv: bytes,
    pagos_csv: bytes,
    pagos_de_avisos: PagosDeAvisos | None = None,
) -> Resultado:
    """Concilia los dos archivos. Si se da `pagos_de_avisos`, suma a los del archivo los pagos
    ya aceptados por aviso para esas facturas (una transacción repetida cuenta una sola vez)."""
    facturas, invalidas_f = leer_facturas(facturas_csv)
    pagos, invalidas_p = leer_pagos(pagos_csv)
    if pagos_de_avisos is not None:
        pagos = pagos + pagos_de_avisos({f.factura for f in facturas})
    return conciliar(facturas, pagos, invalidas_f + invalidas_p)
