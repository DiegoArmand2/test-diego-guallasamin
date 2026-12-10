# Quickstart (validación)

1. Sin Docker: `python -m app.cli conciliar samples/facturas.csv samples/pagos.csv -o resultado.csv` → comparar con la tabla de resultados esperados de [spec.md](spec.md).
2. Con Docker: `docker compose up --build`; luego
   `curl -F facturas=@samples/facturas.csv -F pagos=@samples/pagos.csv localhost:8000/conciliar` y `curl localhost:8000/resultado.csv`.
3. Pruebas: `pytest` (unit + API; integración requiere la base del compose).
4. Robustez: repetir 1 con los CSV de `tests/datos/` (exceso, parcial, moneda cruzada, mayúsculas, filas inválidas).
