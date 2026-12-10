"""Sesión en memoria con el mismo contrato que SesionPostgres (SesionAvisos)."""

from contextlib import contextmanager

from app.application.recibir_aviso import RegistroAviso
from app.domain.modelos import Factura, Pago


class RepoEnMemoria:
    def __init__(self, facturas: list[Factura], pagos: list[Pago] | None = None):
        self.facturas = {f.factura: f for f in facturas}
        self.pagos: list[Pago] = list(pagos or [])
        self.avisos: list[RegistroAviso] = []

    @contextmanager
    def sesion(self):
        yield self

    def pago_existe(self, transaccion):
        return any(p.transaccion == transaccion for p in self.pagos)

    def factura_bloqueada(self, referencia):
        return self.facturas.get(referencia)

    def insertar_pago(self, pago):
        if self.pago_existe(pago.transaccion):
            return False
        self.pagos.append(pago)
        return True

    def pagos_de(self, referencia):
        return [p for p in self.pagos if p.referencia == referencia]

    def guardar_aviso(self, registro):
        self.avisos.append(registro)

    def listar(self, limite=100):
        return [
            {
                "id": i,
                "transaccion": a.transaccion,
                "resultado": a.resultado.value,
                "motivo": a.motivo,
            }
            for i, a in enumerate(reversed(self.avisos), 1)
        ][:limite]
