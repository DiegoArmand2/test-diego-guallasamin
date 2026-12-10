"""Caso de uso: bytes de dos CSV -> Resultado de la conciliación."""

from app.domain.conciliacion import conciliar
from app.domain.lectura import leer_facturas, leer_pagos
from app.domain.modelos import Resultado


def conciliar_archivos(facturas_csv: bytes, pagos_csv: bytes) -> Resultado:
    facturas, invalidas_f = leer_facturas(facturas_csv)
    pagos, invalidas_p = leer_pagos(pagos_csv)
    return conciliar(facturas, pagos, invalidas_f + invalidas_p)
