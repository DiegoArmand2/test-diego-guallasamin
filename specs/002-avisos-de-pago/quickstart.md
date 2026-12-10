# Quickstart (validación)

Requisito: `docker compose up --build` y cargar las facturas de muestra (la Parte 2 aplica avisos sobre facturas ya cargadas):
`curl -F facturas=@samples/facturas.csv -F pagos=@samples/pagos.csv localhost:8000/conciliar`

1. Aviso 1 → `200 aceptado`, asiento 95.20, factura `EC-001-001-000104` → Pagada.
2. Aviso 2 (idéntico) → `409 duplicado`.
3. Aviso 3 (cuerpo `76000`, firma de `760000`) → `401 rechazado`.
4. `docker compose restart app` y reenviar el Aviso 1 → sigue `409 duplicado`.
5. `curl localhost:8000/avisos` → tres registros: aceptado, duplicado, rechazado.

Los comandos `curl` exactos (con `--data-binary` y la firma) están en `samples/avisos.md` y en el README. Ver [contracts/api.md](contracts/api.md).
