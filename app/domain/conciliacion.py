"""Reglas de la conciliación: deduplicar, cruzar pagos con facturas, estado y totales por moneda."""

from collections import defaultdict
from collections.abc import Iterable
from decimal import Decimal

from app.domain.modelos import (
    EstadoFactura,
    EstadoPago,
    Factura,
    FilaInvalida,
    Pago,
    Resultado,
    ResultadoFactura,
    Totales,
)

CERO = Decimal("0")


def deduplicar_pagos(pagos: Iterable[Pago]) -> tuple[list[Pago], list[tuple[Pago, Pago]]]:
    """Una transacción cuenta una sola vez.

    Devuelve (pagos únicos, conflictos). Repetición idéntica: se ignora. Mismo ID con datos
    distintos: se conserva el primero y el par (primero, repetido) queda como conflicto.
    """
    vistos: dict[str, Pago] = {}
    conflictos: list[tuple[Pago, Pago]] = []
    for pago in pagos:
        previo = vistos.get(pago.transaccion)
        if previo is None:
            vistos[pago.transaccion] = pago
        elif previo != pago:
            conflictos.append((previo, pago))
    return list(vistos.values()), conflictos


def estado_factura(monto: Decimal, cobrado: Decimal, motivos: Iterable[str]) -> EstadoFactura:
    """Observada > Pago en exceso > Pagada > Pago parcial > Pendiente."""
    if any(True for _ in motivos):
        return EstadoFactura.OBSERVADA
    if cobrado > monto:
        return EstadoFactura.EXCESO
    if cobrado == monto:
        return EstadoFactura.PAGADA
    if cobrado > 0:
        return EstadoFactura.PARCIAL
    return EstadoFactura.PENDIENTE


class _Acumulado:
    def __init__(self) -> None:
        self.cobrado = CERO
        self.comisiones = CERO
        self.motivos: list[str] = []

    def observar(self, motivo: str) -> None:
        if motivo not in self.motivos:
            self.motivos.append(motivo)


def _indexar_facturas(
    facturas: Iterable[Factura], acumulados: dict[str, _Acumulado]
) -> dict[str, Factura]:
    indice: dict[str, Factura] = {}
    for factura in facturas:
        if factura.factura in indice:
            acumulados[factura.factura].observar("factura repetida en el archivo")
            continue
        indice[factura.factura] = factura
        acumulados[factura.factura] = _Acumulado()
    return indice


def _aplicar_pago(pago: Pago, factura: Factura, acumulado: _Acumulado) -> None:
    if pago.estado is EstadoPago.RECHAZADO:
        return
    if pago.moneda != factura.moneda:
        acumulado.observar(
            f"pago {pago.transaccion} en {pago.moneda} no aplicado: "
            f"la factura es en {factura.moneda}"
        )
        return
    if pago.estado is EstadoPago.APROBADO:
        acumulado.cobrado += pago.monto
        acumulado.comisiones += pago.comision
    else:  # reembolso: resta lo cobrado
        acumulado.cobrado -= abs(pago.monto)


def _resultado_factura(factura: Factura, acumulado: _Acumulado) -> ResultadoFactura:
    motivos = list(acumulado.motivos)
    if factura.monto <= 0:
        motivos.append("monto de la factura inválido")
    if acumulado.cobrado < 0:
        motivos.append("reembolsos mayores a lo cobrado")
    estado = estado_factura(factura.monto, acumulado.cobrado, motivos)
    saldo = max(CERO, factura.monto - max(acumulado.cobrado, CERO)) if factura.monto > 0 else CERO
    return ResultadoFactura(
        factura, estado, tuple(motivos), acumulado.cobrado, saldo, acumulado.comisiones
    )


def totales_por_moneda(resultados: Iterable[ResultadoFactura]) -> dict[str, Totales]:
    cobrado: dict[str, Decimal] = defaultdict(lambda: CERO)
    comisiones: dict[str, Decimal] = defaultdict(lambda: CERO)
    saldo: dict[str, Decimal] = defaultdict(lambda: CERO)
    for r in resultados:
        moneda = r.factura.moneda
        cobrado[moneda] += r.cobrado
        comisiones[moneda] += r.comisiones
        saldo[moneda] += r.saldo
    return {m: Totales(cobrado[m], comisiones[m], saldo[m]) for m in sorted(cobrado)}


def conciliar(
    facturas: Iterable[Factura],
    pagos: Iterable[Pago],
    filas_invalidas: Iterable[FilaInvalida] = (),
) -> Resultado:
    acumulados: dict[str, _Acumulado] = {}
    indice = _indexar_facturas(facturas, acumulados)
    unicos, conflictos = deduplicar_pagos(pagos)
    for primero, repetido in conflictos:
        for referencia in {primero.referencia, repetido.referencia}:
            if referencia in acumulados:
                acumulados[referencia].observar(
                    f"transacción {primero.transaccion} repetida con datos distintos"
                )
    sin_factura: list[Pago] = []
    for pago in unicos:
        factura = indice.get(pago.referencia)
        if factura is None:
            sin_factura.append(pago)
        else:
            _aplicar_pago(pago, factura, acumulados[factura.factura])
    resultados = [_resultado_factura(f, acumulados[i]) for i, f in indice.items()]
    return Resultado(
        resultados, sin_factura, list(filas_invalidas), totales_por_moneda(resultados), unicos
    )
