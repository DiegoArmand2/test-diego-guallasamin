# Sin valores quemados (siempre aplicable)

La herramienta se prueba con **otros archivos** que los del enunciado: nada de referencias, monedas, montos ni
transacciones escritos en el código.

- Monedas, estados (`aprobado`, `rechazado`, `reembolso`) y estados de factura se declaran **una sola vez** como constantes/enum con nombre.
- Clave HMAC, URL de la base, puertos y rutas: configuración por variable de entorno, nunca un literal repetido.
- Los datos del enunciado solo viven en `tests/` y `samples/` (fixtures), no en el código de la aplicación.
- Tolerancias (p. ej. redondeo a 2 decimales) como constante con comentario del porqué.
