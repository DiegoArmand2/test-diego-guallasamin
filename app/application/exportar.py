"""Resultado -> texto CSV (UTF-8 con BOM para que Excel respete las tildes)."""

import csv
import io
from decimal import ROUND_HALF_UP, Decimal

from app.domain.modelos import Resultado

BOM = "﻿"
_CENTAVOS = Decimal("0.01")


def dinero(valor: Decimal) -> str:
    return format(valor.quantize(_CENTAVOS, rounding=ROUND_HALF_UP), "f")


def exportar_csv(resultado: Resultado) -> str:
    salida = io.StringIO()
    w = csv.writer(salida, lineterminator="\n")
    w.writerow(["# FACTURAS"])
    w.writerow(
        [
            "factura",
            "empresa",
            "pais",
            "cliente",
            "moneda",
            "monto",
            "estado",
            "motivo",
            "cobrado",
            "saldo",
            "comisiones",
        ]
    )
    for r in resultado.facturas:
        f = r.factura
        w.writerow(
            [
                f.factura,
                f.empresa,
                f.pais,
                f.cliente,
                f.moneda,
                dinero(f.monto),
                r.estado.value,
                "; ".join(r.motivos),
                dinero(r.cobrado),
                dinero(r.saldo),
                dinero(r.comisiones),
            ]
        )
    w.writerow([])
    w.writerow(["# PAGOS SIN FACTURA"])
    w.writerow(["transaccion", "fecha", "referencia", "moneda", "monto", "estado", "comision"])
    for p in resultado.pagos_sin_factura:
        w.writerow(
            [
                p.transaccion,
                p.fecha,
                p.referencia,
                p.moneda,
                dinero(p.monto),
                p.estado.value,
                dinero(p.comision),
            ]
        )
    w.writerow([])
    w.writerow(["# TOTALES POR MONEDA"])
    w.writerow(["moneda", "total_cobrado", "total_comisiones", "saldo_pendiente"])
    for moneda, t in resultado.totales.items():
        w.writerow([moneda, dinero(t.cobrado), dinero(t.comisiones), dinero(t.saldo)])
    if resultado.filas_invalidas:
        w.writerow([])
        w.writerow(["# FILAS INVALIDAS"])
        w.writerow(["archivo", "linea", "motivo"])
        for fila in resultado.filas_invalidas:
            w.writerow([fila.archivo, fila.linea, fila.motivo])
    return BOM + salida.getvalue()
