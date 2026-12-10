# Reglas de negocio de la conciliación (siempre aplicable)

Fuente: `docs/enunciado.md` (Parte 1 y 2). Lo no dicho ahí se decide con prudencia y se anota como supuesto en el README.

1. Cruce por `referencia` tras normalizar (`strip` + mayúsculas): `pe-f001-0333 ` ≡ `PE-F001-0333`.
2. Solo cuenta `aprobado`. `reembolso` **resta** lo cobrado de esa factura. `rechazado` no cuenta.
3. Un pago solo se aplica a una factura de la **misma moneda**; si no coincide → factura **Observada** (con motivo) y el pago no se aplica.
4. Una misma `transaccion` no se cuenta dos veces (fila repetida exacta; mismo ID con datos distintos → Observada/aviso, no se suma dos veces).
5. Estados de factura: **Pagada** (cobrado = monto), **Pago parcial** (0 < cobrado < monto), **Pendiente** (cobrado = 0), **Pago en exceso** (cobrado > monto), **Observada** (con motivo: moneda distinta, datos inválidos…).
6. Pagos sin factura (referencia inexistente) → listados aparte, sin afectar totales de facturas.
7. Totales **por moneda**: total cobrado, total de comisiones y saldo pendiente por cobrar; nunca mezclar monedas.
8. Datos sucios se revisan **antes** de cruzar: espacios, mayúsculas, montos negativos/no numéricos, monedas desconocidas, filas duplicadas, saltos de línea dentro de un campo (p. ej. fecha partida en facturas.csv).
9. Webhook (Parte 2): firma inválida → rechazar **sin ningún efecto de negocio** (sin pago, asiento ni cambio de factura; el aviso rechazado sí queda en el registro de avisos, supuesto declarado en el README); transacción ya procesada → `duplicado` (aunque se reinicie la app); válido, nuevo y `aprobado` → asiento contable (cuenta, debe, haber) + nuevo estado de la factura; cada aviso y su resultado se guarda.
10. Las decisiones sobre casos límite (mismo ID con datos distintos, comisión de reembolso, referencia mal escrita como `CO-FE2047` vs `CO-FE-2047`) se declaran en el README; no se «arreglan» en silencio.
