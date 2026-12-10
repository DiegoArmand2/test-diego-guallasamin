# Hallazgos de los datos del enunciado

- **Aviso 3**: su firma corresponde al cuerpo con `"monto":760000`; el aviso trae `76000` → firma inválida → debe **rechazarse** (verificado con HMAC-SHA256 y la clave de prueba). El PDF parte `CO-FE-2047` por salto de línea; es un artefacto de impresión.
- **pagos.csv**: `TX-90005` está repetido (duplicado exacto); `TX-90006` y `TX-90007` cobran la misma factura CO-FE-2046 con transacciones distintas (¿pago en exceso o duplicado lógico? decidir y declarar en el README); `TX-90009` en USD contra factura PEN → Observada; `TX-90010` referencia inexistente; `TX-90011` con referencia en minúsculas y espacio final; `TX-90012` reembolso de EC-…101.
- **Aviso 1** (EC-001-001-000104, 95.20 USD) cubre la factura completa → Pagada.
