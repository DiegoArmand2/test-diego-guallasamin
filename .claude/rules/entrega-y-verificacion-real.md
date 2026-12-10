# Entrega y verificación real (siempre aplicable)

- Tests verdes no bastan: **ver la funcionalidad corriendo**. Levantar con `docker compose up --build` desde cero y probar con `curl`.
- Los tres avisos de la Parte 2 se envían **en orden** (1, 2 repetido, 3) con `curl` y la firma real; el README registra la respuesta real de cada uno.
- La firma se calcula sobre los **bytes exactos** del cuerpo; copiar el JSON sin cambiar espacios ni orden (usar `--data-binary`, no `-d` con re-formateo).
- `resultado.csv` lo genera la aplicación (no se escribe a mano) y se regenera con los archivos del enunciado antes de entregar.
- Probar también con archivos distintos: referencia en minúsculas/con espacios, moneda cruzada, duplicados, reembolso, pago sin factura, factura sin pagos, pago en exceso.
- Un clon limpio del repositorio debe levantar en < 10 minutos siguiendo solo el README.
- Reportar con exactitud: qué se verificó, qué no, qué quedó pendiente. No afirmar lo que no se ejecutó.
