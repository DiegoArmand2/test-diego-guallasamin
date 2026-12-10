# Contrato HTTP

## `POST /conciliar` (multipart/form-data)
Campos: `facturas` (archivo CSV), `pagos` (archivo CSV).
- **200** `{ "facturas":[{factura,estado,motivos[],monto,cobrado,saldo,comisiones,moneda}], "pagos_sin_factura":[{transaccion,referencia,moneda,monto}], "filas_invalidas":[{archivo,linea,motivo}], "totales":{"USD":{"cobrado","comisiones","saldo"},…} }`
- **422** `{ "detalle": "Faltan columnas en facturas.csv: monto, moneda" }`

## `GET /resultado.csv`
- **200** `text/csv; charset=utf-8` con el resultado de la última conciliación (secciones: facturas, pagos sin factura, totales por moneda). **404** si no hay ninguna.

## `GET /salud` → `{ "estado": "ok" }` (comprueba la base).

## CLI
`python -m app.cli conciliar <facturas.csv> <pagos.csv> -o resultado.csv` — imprime resumen por moneda; código de salida 0 aunque haya filas inválidas (se listan), 2 si faltan columnas.

## `POST /conciliar/muestra`
Concilia los CSV de muestra del servidor (`SAMPLES_DIR`, por defecto `samples/`); misma respuesta que `POST /conciliar`. 404 si no hay archivos.

## `GET /` (panel)
Página HTML con el panel de conciliación y de avisos (`app/api/panel.html`).
