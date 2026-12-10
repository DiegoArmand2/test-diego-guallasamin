# Avisos de prueba (Parte 2) — enviar en este orden, cuerpo EXACTO, clave `sudcorp-prueba-2026`

Aviso 1 (X-Firma: a8e551e20f83ae7355dda46020063f2bd25b8f89227ff51ca001c8a7f6d89c30)
{"transaccion":"TX-90013","referencia":"EC-001-001-000104","moneda":"USD","monto":95.20,"estado":"aprobado","fecha":"2026-11-25"}

Aviso 2: mismo contenido y misma firma que el Aviso 1 (duplicado).

Aviso 3 (X-Firma: f8013a32cf5950d670224038755a7aa776ab9dfb526c30b54e828ec0467caaf5)
{"transaccion":"TX-90014","referencia":"CO-FE-2047","moneda":"COP","monto":76000,"estado":"aprobado","fecha":"2026-11-26"}

Nota (verificada con HMAC-SHA256): la firma del Aviso 3 corresponde al cuerpo con `"monto":760000`, **no** a `76000`
(ni con `CO-FE2047`). El aviso tal como se entrega tiene el monto alterado → resultado esperado: **rechazado** (firma inválida),
sin registrar nada de negocio. Aviso 1: firma válida → aceptado (factura EC-001-001-000104 pasa a Pagada). Aviso 2: duplicado.
