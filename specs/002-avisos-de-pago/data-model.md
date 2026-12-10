# Data Model (Parte 2)

## Dominio
- **AvisoPago**: `transaccion`, `referencia` (normalizada), `moneda`, `monto: Decimal`, `estado: EstadoPago`, `fecha`.
- **LineaAsiento**: `cuenta`, `debe: Decimal`, `haber: Decimal`. **Asiento**: `moneda`, `lineas[2]`; suma debe = suma haber = monto.
- **ResultadoAviso**: `aceptado | duplicado | rechazado`. **RespuestaAviso**: resultado, motivo, transaccion, asiento?, factura (id, estado, cobrado, saldo)?.

Validación del aviso: JSON objeto; `transaccion`, `referencia`, `moneda`, `monto`, `estado` obligatorios; moneda 3 letras; `estado` ∈ {aprobado, rechazado, reembolso}; `monto` Decimal finito, > 0 si aprobado, ≠ 0 si reembolso.

## Base de datos (cambios en `db/init.sql`)
| Tabla | Campos | Restricciones |
|---|---|---|
| `aviso` | `id` PK, `recibido_en TIMESTAMPTZ`, `cuerpo TEXT` (truncado a 4 000), `firma TEXT` (truncada a 200), `transaccion TEXT NULL`, `resultado TEXT`, `motivo TEXT NULL`, `asiento JSONB NULL`, `estado_factura TEXT NULL` | `ck_aviso_resultado IN ('aceptado','duplicado','rechazado')`, `ix_aviso_transaccion` |
| `pago` (existente) | el aviso aceptado inserta con `origen='aviso'` | `uq_pago_transaccion` garantiza la idempotencia |

No hay `UNIQUE` en `aviso.transaccion`: un mismo ID puede tener varios avisos (aceptado, luego duplicados, o rechazados previos).
