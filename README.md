# Conciliador de pagos Sudcorp (prueba técnica)

Conciliador de cobros + avisos de pago firmados + base de datos. Enunciado: [docs/enunciado.md](docs/enunciado.md).

## Cómo ejecutarlo (menos de 10 minutos)

Requisitos: Docker con Compose v2.

```bash
cp .env.example .env            # valores de ejemplo para desarrollo
docker compose up --build       # levanta la aplicación (puerto 8000) y PostgreSQL 16
```
Si el puerto 8000 está ocupado: `APP_PORT=8010 docker compose up --build`.

### Parte 1: conciliar
```bash
curl -F facturas=@samples/facturas.csv -F pagos=@samples/pagos.csv http://localhost:8000/conciliar
curl http://localhost:8000/resultado.csv -o resultado.csv
```
Sin Docker (Python 3.12): `pip install -e .` y
`python -m app.cli conciliar samples/facturas.csv samples/pagos.csv -o resultado.csv`.

Pruebas: `pip install -e ".[dev]" && pytest` (la de integración usa `TEST_DATABASE_URL`).

## Estado por parte

| Parte | Estado |
|---|---|
| 1 Conciliador | Hecha: CLI, API, `resultado.csv`, pruebas con archivos distintos a los del enunciado |
| 2 Avisos (webhook) | Pendiente |
| 3 Infraestructura | Docker listo; respuestas pendientes |
| 4 Soporte | Pendiente |
| 5 Explicación del código | Pendiente |

## Parte 1: supuestos de negocio

- Referencias se normalizan (`strip`, mayúsculas): `pe-f001-0333 ` cruza con `PE-F001-0333`. `CO-FE2047` ≠ `CO-FE-2047` (no se adivina).
- Una transacción repetida **idéntica** cuenta una vez. Dos IDs distintos con el mismo importe son dos pagos: `CO-FE-2046` queda **Pago en exceso**.
- Mismo ID con datos distintos: cuenta el primero y la factura queda **Observada**.
- La comisión de un pago aprobado se conserva aunque luego se reembolse. Las comisiones de pagos no aplicados no suman.
- Un pago en otra moneda no se aplica y deja la factura **Observada** con el motivo.
- Saldo pendiente por factura: `max(0, monto − cobrado)`; los totales por moneda incluyen todas las facturas de esa moneda.
- Filas inválidas (monto no numérico, estado o moneda desconocidos…) se reportan con archivo, línea y motivo y no detienen el cruce.
- `resultado.csv` (UTF-8 con BOM) tiene secciones: facturas, pagos sin factura, totales por moneda y filas inválidas.

## Herramientas de IA

Claude Code (Sonnet 5.5): estructura Spec Kit, implementación y pruebas de la Parte 1. (Se ampliará al cerrar el proyecto.)
