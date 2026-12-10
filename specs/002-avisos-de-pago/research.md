# Research: Recepción de avisos de pago

| Decisión | Elección | Alternativas descartadas |
|---|---|---|
| Cuerpo para la firma | `await request.body()` (bytes crudos) | Modelo Pydantic en el parámetro: re-serializa el JSON y la firma deja de coincidir |
| Comparación | `hmac.compare_digest` sobre `bytes` (firma recibida en minúsculas, ASCII) | `==`: ataque de temporización; `compare_digest` con `str` falla con no‑ASCII |
| Idempotencia | `UNIQUE(transaccion)` en `pago` + `INSERT … ON CONFLICT DO NOTHING RETURNING` | `SELECT` previo solo: condición de carrera; caché en memoria: se pierde al reiniciar |
| Orden de validaciones | firma → contenido → duplicado → factura → inserción | Duplicado antes de la firma: filtraría qué transacciones existen a un emisor no autenticado |
| Concurrencia por factura | `SELECT … FOR UPDATE` de la fila de `factura` en la misma transacción | Bloqueo global: serializa todo; sin bloqueo: estados calculados con datos viejos |
| Atomicidad | pago + aviso en la misma transacción del pool (`with pool.connection()`) | Dos transacciones: un pago aplicado sin su registro, o al revés |
| Monto del JSON | `json.loads(..., parse_float=Decimal)` | `float`: pierde exactitud |
| Asiento | dos líneas (debe Bancos, haber Cuentas por cobrar), inverso en reembolso; nombres desde configuración | Plan de cuentas completo: fuera de alcance |
| Aviso de firma inválida | se guarda como auditoría (sin transacción, cuerpo truncado) y no consume la transacción | No guardarlo: contradice el punto 4 del enunciado |
| Esquema | `db/init.sql` (la base se crea con el contenedor) | Migraciones: excesivo |

Sin `NEEDS CLARIFICATION` pendientes.
