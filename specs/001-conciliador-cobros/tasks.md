---
description: "Tareas: Conciliador de cobros"
---

# Tasks: Conciliador de cobros

**Input**: `specs/001-conciliador-cobros/` (plan.md, spec.md, data-model.md, contracts/api.md, research.md, quickstart.md)
**Tests**: incluidos (la constitución exige reglas de negocio probadas y datos distintos a los del enunciado).
**Formato**: `- [ ] T### [P] [US#] descripción con ruta`

## Phase 1: Setup

- [x] T001 Crear `pyproject.toml` (Python 3.12; fastapi, uvicorn, python-multipart, psycopg[binary,pool]; dev: pytest, httpx, ruff) y paquetes vacíos `app/{domain,application,infrastructure,api}/__init__.py`, `tests/{unit,api,integration}/`
- [x] T002 [P] Crear `app/config.py` que lea `DATABASE_URL`, `WEBHOOK_SECRET` y `SAMPLES_DIR` de variables de entorno, y `.env.example` (valores de ejemplo, sin secretos reales)
- [x] T003 [P] Configurar ruff en `pyproject.toml` (complejidad ≤ 10, longitud de línea) y pytest (`testpaths = tests`)

## Phase 2: Foundational (bloquea todas las historias)

- [x] T004 Definir en `app/domain/modelos.py` las constantes/enums `EstadoPago`, `EstadoFactura` y los dataclasses `Factura`, `Pago`, `ResultadoFactura`, `FilaInvalida`, `Totales`, `Resultado`
- [x] T005 Implementar en `app/domain/normalizacion.py`: `normalizar_referencia` (strip + mayúsculas), `normalizar_moneda`, `normalizar_estado`, `parsear_monto` (→ `Decimal`, rechaza NaN/inf/no numérico, acepta `1150`, `1150.0`)
- [x] T006 [P] Pruebas unitarias de normalización en `tests/unit/test_normalizacion.py` (`pe-f001-0333 `, `Aprobado `, `1150.0`, `abc`, vacío)
- [x] T007 Implementar en `app/domain/lectura.py` la lectura de CSV (`utf-8-sig`, cabeceras con strip, filas en blanco) que devuelva filas válidas y `FilaInvalida` (archivo, línea, motivo); error con columnas faltantes
- [x] T008 [P] Pruebas de lectura en `tests/unit/test_lectura.py` (BOM, fila con monto no numérico, moneda vacía, estado desconocido, cabecera incompleta, solo encabezado)

## Phase 3: User Story 1 - Conciliar cobros contra facturas (P1) 🎯 MVP

**Goal**: estado correcto de cada factura y pagos sin factura.
**Independent Test**: CLI con `samples/` coincide con la tabla de resultados esperados de spec.md.

- [x] T009 [P] [US1] Pruebas de dominio en `tests/unit/test_conciliacion.py` que cubren spec US1-AC1..AC9 y los casos de borde (exceso por IDs distintos, mismo ID con datos distintos, reembolso mayor al cobrado, factura repetida, monto ≤ 0, prioridad de Observada)
- [x] T010 [P] [US1] Crear CSV distintos a los del enunciado en `tests/datos/` (otras monedas y referencias, exceso, parcial, moneda cruzada, mayúsculas, sin factura)
- [x] T011 [US1] Implementar en `app/domain/conciliacion.py` `deduplicar_pagos` (clave `transaccion`; detecta repetición idéntica vs datos distintos)
- [x] T012 [US1] Implementar en `app/domain/conciliacion.py` `estado_factura(monto, cobrado, motivos)` con la prioridad Observada > Pago en exceso > Pagada > Pago parcial > Pendiente
- [x] T013 [US1] Implementar en `app/domain/conciliacion.py` `conciliar(facturas, pagos) -> Resultado`: índice de facturas por referencia, aplicar aprobados/reembolsos/rechazados, regla de misma moneda, pagos sin factura, motivos acumulados
- [x] T014 [US1] Caso de uso `app/application/conciliar.py`: bytes de dos CSV → lectura → `conciliar` → `Resultado` (incluye filas inválidas)

**Checkpoint**: T009 verde con los datos de `samples/` y `tests/datos/`.

## Phase 4: User Story 2 - Totales por moneda (P1)

**Goal**: cobrado, comisiones y saldo por moneda, sin mezclar.
**Independent Test**: totales de `samples/` = USD 480.50/48.92/3545.20, COP 28 650 000/859 500/760 000, PEN 14 900.00/447.00/1890.40.

- [x] T015 [P] [US2] Pruebas de totales en `tests/unit/test_totales.py` (por moneda, saldo nunca negativo, comisiones de pagos no aplicados excluidas)
- [x] T016 [US2] Implementar `totales_por_moneda` en `app/domain/conciliacion.py` y usarlo en `conciliar`

## Phase 5: User Story 3 - Exportar resultado.csv + CLI (P1)

**Goal**: `resultado.csv` generado por la aplicación.
**Independent Test**: `python -m app.cli conciliar samples/facturas.csv samples/pagos.csv -o resultado.csv` produce un archivo legible con facturas, pagos sin factura y totales.

- [x] T017 [P] [US3] Pruebas de exportación en `tests/unit/test_exportar.py` (tildes, comas con comillas, secciones, valores iguales al `Resultado`)
- [x] T018 [US3] Implementar `app/application/exportar.py` (`Resultado` → texto CSV UTF-8 con BOM, secciones facturas / pagos sin factura / filas inválidas / totales)
- [x] T019 [US3] Implementar `app/cli.py` (`conciliar <facturas> <pagos> -o`), resumen por moneda en consola, código de salida 2 si faltan columnas
- [x] T020 [US3] Generar y versionar `resultado.csv` en la raíz con los archivos de `samples/` usando el CLI

## Phase 6: User Story 4 - Datos sucios (P2)

**Goal**: filas inválidas reportadas, nunca silenciadas.
**Independent Test**: archivos con errores → se informan con línea y motivo y el resto se concilia.

- [x] T021 [P] [US4] Pruebas en `tests/unit/test_datos_sucios.py` (US4-AC1..AC4: fila inválida, BOM/blancos, columnas faltantes, factura duplicada → Observada)
- [x] T022 [US4] Completar validaciones en `app/domain/lectura.py` y `conciliacion.py` hasta cubrir T021 (factura repetida → Observada con motivo)

## Phase 7: API y persistencia

- [x] T023 Crear `db/init.sql` (tablas `factura`, `pago` con `uq_pago_transaccion`, `conciliacion`, índices, checks, según data-model.md)
- [x] T024 Implementar `app/infrastructure/db.py` (pool psycopg desde `DATABASE_URL`, cierre ordenado) y `app/infrastructure/repositorio.py` (guardar facturas/pagos únicos con `ON CONFLICT DO NOTHING`, guardar y leer última conciliación; consultas parametrizadas)
- [x] T025 Implementar `app/api/main.py`: `POST /conciliar` (multipart, 422 con columnas faltantes), `GET /resultado.csv` (404 si no hay), `GET /salud`; abrir/cerrar el pool en el ciclo de vida de la app
- [x] T026 [P] Pruebas de API en `tests/api/test_conciliar.py` (TestClient con repositorio falso: 200, 422, 404, contenido de `resultado.csv`)
- [x] T027 [P] Prueba de integración en `tests/integration/test_repositorio.py` (base real: duplicado no se inserta dos veces; marcar `integration`)

## Phase 8: Contenedores y entrega

- [x] T028 Crear `Dockerfile` (python:3.12-slim, instala dependencias, uvicorn) y `docker-compose.yml` (app + postgres:16, healthcheck, `db/init.sql` en `docker-entrypoint-initdb.d`, variables desde `.env`)
- [x] T029 Verificación real: `docker compose down -v && docker compose up --build`, `curl` de `/conciliar` y `/resultado.csv` con `samples/`, y con `tests/datos/`
- [ ] T030 [P] Ejecutar `/tests` y `/verify`; correr `ruff check .` y `pytest`
- [ ] T031 [P] Redactar en `README.md` la sección de Parte 1 (ejecución en < 10 min, supuestos, qué quedó pendiente, IA usada) y apuntes para Parte 5 (archivo y función reales)

## Dependencias y orden

- Setup → Foundational → US1 → US2 → US3 → US4 → API/persistencia → Contenedores.
- US2 depende de US1 (`conciliar`); US3 depende de US1+US2; US4 refina lectura/conciliación; API depende de US1–US3.
- Paralelo: T002/T003, T006/T008, T009/T010, T015, T017, T021, T026/T027, T030/T031 (archivos distintos).

## MVP

Phases 1–5 (CLI funcionando con `resultado.csv`, sin Docker) → luego US4 y API/Docker.
