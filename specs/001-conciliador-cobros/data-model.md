# Data Model

## Dominio (en memoria)
- **Factura**: `factura`(id), `empresa`, `pais`, `cliente`, `moneda`, `monto: Decimal`, `fecha_emision`.
- **Pago**: `transaccion`, `fecha`, `referencia` (normalizada), `moneda`, `monto: Decimal`, `estado ∈ {aprobado, rechazado, reembolso}`, `comision: Decimal`.
- **ResultadoFactura**: factura + `estado ∈ {Pagada, Pago parcial, Pendiente, Pago en exceso, Observada}`, `motivos[]`, `cobrado`, `saldo`, `comisiones`.
- **Resultado**: `facturas[]`, `pagos_sin_factura[]`, `filas_invalidas[] (archivo, linea, motivo)`, `totales{moneda: (cobrado, comisiones, saldo)}`.

Reglas de validación: moneda 3 letras A–Z; monto `Decimal` finito; aprobado/rechazado con monto > 0 y reembolso con monto ≠ 0 (se usa su valor absoluto como resta); comisión ≥ 0 (vacía = 0); factura con monto > 0.

## Base de datos (`db/init.sql`)
| Tabla | Campos | Restricciones |
|---|---|---|
| `factura` | `factura` PK, `empresa`, `pais`, `cliente`, `moneda`, `monto NUMERIC(18,2)`, `fecha_emision DATE` | `ck_factura_monto` (> 0) |
| `pago` | `id` PK, `transaccion` UNIQUE, `fecha`, `referencia`, `moneda`, `monto NUMERIC(18,2)`, `estado`, `comision NUMERIC(18,2)`, `origen` (`csv`/`aviso`) | `uq_pago_transaccion`, `ck_pago_estado`, `ix_pago_referencia` |
| `conciliacion` | `id` PK, `creada_en TIMESTAMPTZ`, `resultado_csv TEXT` | — |

La Parte 2 añadirá `aviso` (aviso recibido y resultado). Los importes de un reembolso se guardan con su signo del archivo.
