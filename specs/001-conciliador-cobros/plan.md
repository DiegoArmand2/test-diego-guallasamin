# Implementation Plan: Conciliador de cobros

**Branch**: `feat/001-conciliador-cobros` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

Núcleo de dominio puro (Python, `Decimal`) que normaliza, valida, deduplica y cruza pagos con facturas y produce estados y totales
por moneda. Se expone por **CLI** (sin base de datos, genera `resultado.csv`) y por **API HTTP** (`POST /conciliar` con los dos CSV,
`GET /resultado.csv`). La API persiste facturas y pagos cargados en PostgreSQL, que es la misma base que usará la Parte 2 (avisos).

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**: FastAPI, Uvicorn, python-multipart, psycopg 3 (`psycopg[binary,pool]`); pruebas: pytest, httpx; estilo: ruff
**Storage**: PostgreSQL 16 (Docker Compose); esquema aplicado al arrancar desde `db/init.sql`
**Testing**: pytest (unit del dominio, API con TestClient, integración con la base del compose)
**Target Platform**: Linux, contenedores (`docker compose up --build`)
**Project Type**: web-service + CLI sobre el mismo dominio
**Performance Goals**: 10 000 pagos conciliados y exportados en < 5 s (SC-003)
**Constraints**: dinero solo con `Decimal`; resultado determinista; sin valores del enunciado en código; sin secretos en el repo
**Scale/Scope**: lotes de hasta decenas de miles de filas, leídos en una pasada, cruce O(n) con diccionarios

## Constitution Check

| Principio | Cumplimiento |
|---|---|
| 1 El enunciado manda | spec derivada de `docs/enunciado.md`; supuestos en la spec |
| 2 Funcionando a medias | Parte 1 es independiente (CLI funciona sin Docker) |
| 3 Datos distintos | reglas en dominio, sin literales de muestra; pruebas con CSV adicionales |
| 4 `Decimal` | `app/domain/dinero.py` parsea a `Decimal`; columnas `NUMERIC(18,2)` |
| 5 Idempotencia en la base | `pago.transaccion UNIQUE`, `INSERT … ON CONFLICT DO NOTHING` |
| 6 Webhook seguro | fuera de esta spec; la base y el módulo `config` ya contemplan `WEBHOOK_SECRET` por entorno |
| 7 Backend + base reales | FastAPI + PostgreSQL en Compose |
| 8 Entrega explicable | archivos/funciones fijados en la estructura de abajo para la Parte 5 |
| 9 Reglas en dominio | `app/domain/` sin importar FastAPI ni psycopg |

Sin violaciones; no hay Complexity Tracking.

## Project Structure

### Documentation
```text
specs/001-conciliador-cobros/
├── plan.md  research.md  data-model.md  quickstart.md
└── contracts/api.md
```

### Source Code
```text
app/
├── config.py                 # lee DATABASE_URL, WEBHOOK_SECRET, etc. de variables de entorno
├── domain/
│   ├── modelos.py            # Factura, Pago, EstadoFactura, EstadoPago, ResultadoFactura, Totales
│   ├── normalizacion.py      # referencia, moneda, estado, Decimal
│   ├── lectura.py            # CSV -> filas válidas + filas inválidas (línea, motivo)
│   └── conciliacion.py       # deduplicar, cruzar, estado_factura(), totales_por_moneda()
├── application/
│   ├── conciliar.py          # caso de uso: bytes de CSV -> Resultado
│   └── exportar.py           # Resultado -> resultado.csv
├── infrastructure/
│   ├── db.py                 # pool/conexión psycopg, esquema
│   └── repositorio.py        # guardar facturas/pagos/conciliación (consultas parametrizadas)
├── api/main.py               # FastAPI: POST /conciliar, GET /resultado.csv, GET /salud
└── cli.py                    # python -m app.cli conciliar facturas.csv pagos.csv -o resultado.csv
db/init.sql                   # tablas e índices
tests/{unit,api,integration}/ # + tests/datos/ (CSV distintos a los del enunciado)
samples/                      # CSV del enunciado
Dockerfile  docker-compose.yml  .env.example  pyproject.toml
```

**Structure Decision**: proyecto único con capas `api → application → domain ← infrastructure`; el CLI reutiliza `application` sin base de datos.

## Decisiones de diseño relevantes

- **Estado de factura** (`domain/conciliacion.py::estado_factura`): prioridad `Observada` (motivos acumulados) > `Pago en exceso` (cobrado > monto) > `Pagada` (cobrado = monto) > `Pago parcial` (0 < cobrado < monto) > `Pendiente`.
- **Deduplicación**: clave `transaccion`; repetición idéntica se ignora; mismo ID con datos distintos se ignora y marca la factura Observada.
- **Persistencia**: `POST /conciliar` guarda facturas y pagos únicos (alimenta la Parte 2) y el CSV resultante; `GET /resultado.csv` devuelve el último.
- **Errores**: cabeceras faltantes → 422 con columnas; filas inválidas se devuelven en la respuesta, nunca abortan.
