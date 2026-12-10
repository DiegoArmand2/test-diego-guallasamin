# Contrato HTTP (Parte 2)

## `POST /avisos`
Encabezado `X-Firma`: HMAC-SHA256 hexadecimal del cuerpo exacto con la clave `WEBHOOK_SECRET`. Cuerpo: JSON del aviso (`Content-Type: application/json`).

| Resultado | HTTP | Cuerpo |
|---|---|---|
| aceptado | 200 | `{"resultado":"aceptado","transaccion":"TX-90013","asiento":{"moneda":"USD","lineas":[{"cuenta":"Bancos / pasarela","debe":"95.20","haber":"0.00"},{"cuenta":"Cuentas por cobrar clientes","debe":"0.00","haber":"95.20"}]},"factura":{"factura":"EC-001-001-000104","estado":"Pagada","cobrado":"95.20","saldo":"0.00"}}` |
| duplicado | 409 | `{"resultado":"duplicado","transaccion":"TX-90013","motivo":"transacción ya procesada"}` |
| rechazado: firma | 401 | `{"resultado":"rechazado","motivo":"firma inválida"}` |
| rechazado: contenido/negocio | 422 | `{"resultado":"rechazado","motivo":"factura no encontrada | moneda distinta | aviso inválido: <detalle>"}` |
| rechazado: tamaño | 413 | `{"resultado":"rechazado","motivo":"aviso demasiado grande"}` |

Un aviso `rechazado` (estado del pago) o sin asiento devuelve `asiento: null`. Todos los casos quedan guardados en la tabla `aviso`.

## `GET /avisos` (apoyo de revisión)
Lista los avisos guardados (más recientes primero): `[{id, recibido_en, transaccion, resultado, motivo, asiento, estado_factura}]`.
