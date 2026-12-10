"""Caso de uso: recorrido completo de un aviso de pago.

Orden (cada paso decide y corta): tamaño -> firma -> contenido -> duplicado -> factura ->
inserción del pago -> estado nuevo y asiento -> registro del aviso.
Pago y aviso se confirman en la misma transacción (la que abre `abrir_sesion`).
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

from app.domain.asiento import generar_asiento
from app.domain.aviso import AvisoInvalido, AvisoPago, parsear_aviso
from app.domain.conciliacion import conciliar
from app.domain.firma import firma_valida
from app.domain.modelos import (
    CausaRechazo,
    EstadoPago,
    Factura,
    Pago,
    RespuestaAviso,
    ResultadoAviso,
)

COMISION_DEL_AVISO = 0  # el aviso no trae comisión; se concilia por archivo (Parte 1)


@dataclass(frozen=True)
class RegistroAviso:
    cuerpo: bytes
    firma: str
    transaccion: str | None
    resultado: ResultadoAviso
    motivo: str | None
    asiento: dict | None = None
    estado_factura: str | None = None


class SesionAvisos(Protocol):
    """Una transacción de base de datos."""

    def pago_existe(self, transaccion: str) -> bool: ...
    def factura_bloqueada(self, referencia: str) -> Factura | None: ...
    def insertar_pago(self, pago: Pago) -> bool: ...
    def pagos_de(self, referencia: str) -> list[Pago]: ...
    def guardar_aviso(self, registro: RegistroAviso) -> None: ...


AbrirSesion = Callable[[], AbstractContextManager[SesionAvisos]]


@dataclass(frozen=True)
class Cuentas:
    debe: str
    haber: str


def _rechazo(causa: CausaRechazo, motivo: str, transaccion: str | None = None) -> RespuestaAviso:
    return RespuestaAviso(ResultadoAviso.RECHAZADO, transaccion, motivo, causa)


def _guardar(abrir_sesion: AbrirSesion, registro: RegistroAviso) -> None:
    with abrir_sesion() as sesion:
        sesion.guardar_aviso(registro)


def _pago_desde(aviso: AvisoPago) -> Pago:
    return Pago(
        aviso.transaccion,
        aviso.fecha,
        aviso.referencia,
        aviso.moneda,
        aviso.monto,
        aviso.estado,
        COMISION_DEL_AVISO,
    )


def _validar_contra_factura(aviso: AvisoPago, factura: Factura | None) -> str | None:
    if factura is None:
        return "factura no encontrada"
    cuenta = aviso.estado is not EstadoPago.RECHAZADO
    if cuenta and aviso.moneda != factura.moneda:
        return f"moneda distinta: el aviso es en {aviso.moneda} y la factura en {factura.moneda}"
    return None


def _procesar(sesion: SesionAvisos, aviso: AvisoPago, cuentas: Cuentas, cuerpo: bytes, firma: str):
    if sesion.pago_existe(aviso.transaccion):
        return _duplicado(sesion, aviso, cuerpo, firma)
    factura = sesion.factura_bloqueada(aviso.referencia)
    motivo = _validar_contra_factura(aviso, factura)
    if motivo:
        sesion.guardar_aviso(
            RegistroAviso(cuerpo, firma, aviso.transaccion, ResultadoAviso.RECHAZADO, motivo)
        )
        return _rechazo(CausaRechazo.NEGOCIO, motivo, aviso.transaccion)
    if not sesion.insertar_pago(_pago_desde(aviso)):  # otro aviso idéntico ganó la carrera
        return _duplicado(sesion, aviso, cuerpo, firma)
    nueva = conciliar([factura], sesion.pagos_de(aviso.referencia)).facturas[0]
    asiento = generar_asiento(aviso, cuentas.debe, cuentas.haber)
    sesion.guardar_aviso(
        RegistroAviso(
            cuerpo,
            firma,
            aviso.transaccion,
            ResultadoAviso.ACEPTADO,
            None,
            asiento.a_dict() if asiento else None,
            nueva.estado.value,
        )
    )
    return RespuestaAviso(ResultadoAviso.ACEPTADO, aviso.transaccion, None, None, asiento, nueva)


def _duplicado(sesion: SesionAvisos, aviso: AvisoPago, cuerpo: bytes, firma: str):
    motivo = "transacción ya procesada"
    sesion.guardar_aviso(
        RegistroAviso(cuerpo, firma, aviso.transaccion, ResultadoAviso.DUPLICADO, motivo)
    )
    return RespuestaAviso(ResultadoAviso.DUPLICADO, aviso.transaccion, motivo)


def recibir_aviso(
    abrir_sesion: AbrirSesion,
    secreto: bytes,
    cuentas: Cuentas,
    cuerpo: bytes,
    firma: str | None,
    max_bytes: int,
) -> RespuestaAviso:
    firma = firma or ""
    if len(cuerpo) > max_bytes:
        motivo = "aviso demasiado grande"
        _guardar(
            abrir_sesion,
            RegistroAviso(cuerpo[:max_bytes], firma, None, ResultadoAviso.RECHAZADO, motivo),
        )
        return _rechazo(CausaRechazo.TAMANO, motivo)
    if not firma_valida(secreto, cuerpo, firma):
        motivo = "firma inválida"
        _guardar(abrir_sesion, RegistroAviso(cuerpo, firma, None, ResultadoAviso.RECHAZADO, motivo))
        return _rechazo(CausaRechazo.FIRMA, motivo)
    try:
        aviso = parsear_aviso(cuerpo)
    except AvisoInvalido as error:
        motivo = f"aviso inválido: {error}"
        _guardar(abrir_sesion, RegistroAviso(cuerpo, firma, None, ResultadoAviso.RECHAZADO, motivo))
        return _rechazo(CausaRechazo.CONTENIDO, motivo)
    with abrir_sesion() as sesion:
        return _procesar(sesion, aviso, cuentas, cuerpo, firma)
