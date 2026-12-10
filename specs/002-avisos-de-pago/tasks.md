---
description: "Tareas: Recepción de avisos de pago"
---

# Tasks: Recepción de avisos de pago

**Input**: `specs/002-avisos-de-pago/` (plan.md, spec.md, data-model.md, contracts/api.md, research.md, quickstart.md)
**Prerrequisito**: Parte 1 completa (tablas `factura` y `pago`, `domain/conciliacion.py`).
**Tests**: incluidos (constitución: webhook y reglas probados). **Formato**: `- [ ] T### [P] [US#] descripción con ruta`

## Phase 1: Setup

- [x] T001 Ampliar `app/config.py`: `cuenta_debe()`, `cuenta_haber()` (valores por defecto como constantes con nombre), `max_aviso_bytes()`; documentar las variables en `.env.example`
- [x] T002 Agregar la tabla `aviso` (campos, `ck_aviso_resultado`, `ix_aviso_transaccion`) a `db/init.sql` según data-model.md

## Phase 2: Foundational (dominio puro, bloquea las historias)

- [x] T003 [P] Implementar `app/domain/firma.py`: `calcular_firma(secreto: bytes, cuerpo: bytes) -> str` y `firma_valida(secreto, cuerpo, firma_recibida)` con `hmac.compare_digest` sobre bytes (minúsculas, tolera no ASCII / no hex sin lanzar)
- [x] T004 [P] Implementar `app/domain/aviso.py`: `AvisoPago`, `AvisoInvalido`, `parsear_aviso(cuerpo: bytes)` (JSON objeto, campos obligatorios, `parse_float=Decimal`, normalización y reglas de monto/estado/moneda reutilizando `normalizacion.py`)
- [x] T005 [P] Implementar `app/domain/asiento.py`: `Asiento`, `LineaAsiento`, `generar_asiento(aviso, cuenta_debe, cuenta_haber)` (cobro; reembolso inverso; `None` para `rechazado`; debe = haber)
- [x] T006 [P] Definir en `app/domain/modelos.py` `ResultadoAviso` (aceptado/duplicado/rechazado) y `RespuestaAviso` (resultado, motivo, transaccion, asiento, factura)
- [x] T007 [P] Pruebas `tests/unit/test_firma.py`: firma de los Avisos 1 y 3 del enunciado (1 válida; 3 inválida con `76000` y válida solo con `760000`), 10 variantes inválidas (espacio extra, orden distinto, otra clave, vacía, truncada, no hex, mayúsculas válidas, no ASCII)
- [x] T008 [P] Pruebas `tests/unit/test_aviso.py`: JSON inválido, campos faltantes, monto no numérico/≤ 0, estado desconocido, moneda inválida, `Decimal` exacto (95.20), normalización de referencia
- [x] T009 [P] Pruebas `tests/unit/test_asiento.py`: cobro balanceado, reembolso inverso, `rechazado` sin asiento

## Phase 3: User Story 1 - Aceptar un aviso válido (P1) 🎯 MVP

**Goal**: aceptado + asiento + nuevo estado de la factura.
**Independent Test**: con `samples/` cargadas, el Aviso 1 → aceptado, asiento 95.20, factura `EC-001-001-000104` Pagada.

- [x] T010 [P] [US1] Repositorio en memoria `tests/fakes.py` (`SesionFalsa`, mismo contrato que el real) y pruebas `tests/unit/test_recibir_aviso.py` para US1-AC1..AC4 (Pagada, Pago parcial, Pago en exceso, coherencia con `conciliar`)
- [x] T011 [US1] Definir el puerto `SesionAvisos` (Protocol) y escribir `app/application/recibir_aviso.py::recibir_aviso(abrir_sesion, secreto, cuentas, cuerpo, firma)` con los pasos 1–8 del plan (camino aceptado: factura, insertar pago, `conciliar([factura], pagos_de(ref))`, asiento, guardar aviso)
- [x] T012 [US1] Implementar `app/infrastructure/repositorio_avisos.py`: sesión transaccional sobre el pool (`pago_existe`, `factura_bloqueada` con `FOR UPDATE`, `insertar_pago` con `ON CONFLICT DO NOTHING RETURNING`, `pagos_de`, `guardar_aviso`), una transacción por aviso
- [x] T013 [US1] Agregar `POST /avisos` en `app/api/main.py`: `await request.body()` (bytes crudos), encabezado `X-Firma`, mapeo resultado → HTTP (200/409/401/422/413) según contracts/api.md; JSON con `Decimal` como texto

## Phase 4: User Story 2 - Rechazar firma inválida (P1)

**Goal**: sin efecto de negocio; la transacción no se consume.
**Independent Test**: Aviso 3 → 401 rechazado; ningún pago ni cambio de factura; luego el contenido bien firmado se acepta.

- [x] T014 [P] [US2] Pruebas en `tests/unit/test_recibir_aviso.py` para US2-AC1..AC4 (Aviso 3, sin firma/no hex, rechazado y luego aceptado, espacio extra)
- [x] T015 [US2] Completar en `recibir_aviso` el camino de firma inválida (guardar aviso rechazado sin `transaccion`, sin abrir `pago`/`factura`) y verificar que ningún camino de rechazo inserta pago

## Phase 5: User Story 3 - Duplicados (P1)

**Goal**: misma transacción nunca dos veces, tras reinicio y en concurrencia.
**Independent Test**: Aviso 1, Aviso 2 → 409; reiniciar y reenviar → 409.

- [x] T016 [P] [US3] Pruebas unitarias US3-AC1 y AC3 (duplicado por aviso previo y por pago ya cargado desde CSV) en `tests/unit/test_recibir_aviso.py`
- [x] T017 [US3] Completar en `recibir_aviso` la detección de duplicado (pre-chequeo `pago_existe` + carrera con `ON CONFLICT`) y guardar el aviso como duplicado
- [x] T018 [P] [US3] Prueba de integración `tests/integration/test_avisos_bd.py` (base real): duplicado tras crear un repositorio/pool nuevo (equivale a reinicio) y 100 avisos idénticos concurrentes → 1 aceptado + 99 duplicados

## Phase 6: User Story 4 - Guardar cada aviso (P1)

**Independent Test**: avisos 1, 2 y 3 → tres filas: aceptado, duplicado, rechazado, con motivo.

- [x] T019 [P] [US4] Pruebas US4-AC1..AC3 (3 registros con resultado y motivo; el rechazado no crea pago; persisten tras reinicio) en `tests/unit/test_recibir_aviso.py` y `tests/integration/test_avisos_bd.py`
- [x] T020 [US4] Implementar `GET /avisos` (lista de avisos guardados) en `app/api/main.py` y `listar_avisos` en el repositorio; truncar `cuerpo`/`firma` al guardar

## Phase 7: User Story 5 - Avisos firmados que no se aplican (P2)

**Independent Test**: referencia inexistente, moneda distinta y contenido inválido → rechazado con motivo, sin consumir la transacción.

- [x] T021 [P] [US5] Pruebas US5-AC1..AC5 (factura no encontrada, moneda distinta, JSON inválido/campos faltantes, estado `rechazado` aceptado sin asiento, `reembolso` resta y asiento inverso) en `tests/unit/test_recibir_aviso.py`
- [x] T022 [US5] Completar en `recibir_aviso` los rechazos de negocio, el aviso `rechazado`/`reembolso` y el límite de tamaño (413); verificar que el rechazo por negocio no inserta el pago

## Phase 8: API, Docker y entrega

- [x] T023 [P] Pruebas de API `tests/api/test_avisos_api.py` (TestClient + sesión falsa): códigos 200/409/401/422/413 y cuerpo crudo (la firma no se rompe por re-serializar)
- [x] T024 Verificación real: `docker compose down -v && up --build`, cargar `samples/` con `/conciliar`, enviar con `curl --data-binary` los Avisos 1, 2 y 3 en orden, `docker compose restart app` + reenvío del 1, y `GET /avisos`; registrar respuestas reales
- [x] T025 [P] Ejecutar `ruff check .` y `pytest` (incluida la integración con `TEST_DATABASE_URL`); ejecutar `/tests` y `/verify`
- [x] T026 [P] README: comandos `curl` exactos de los tres avisos, respuestas reales, supuestos de la Parte 2 y apuntes para la Parte 5 (archivo y función reales: firma, recorrido del aviso, conexión)

## Dependencias y orden

- Setup → Foundational (T003–T009 en paralelo) → US1 (T010–T013) → US2 → US3 → US4 → US5 → Phase 8.
- US2–US5 amplían `recibir_aviso` (mismo archivo): secuenciales. Las pruebas `[P]` de cada historia se escriben antes de su implementación.
- Paralelo: T003–T009, y las pruebas T014/T016/T019/T021, T023, T025/T026.

## MVP

Phases 1–3 + 4 (aceptar y rechazar por firma, con el endpoint funcionando) → luego duplicados, registro completo y rechazos de negocio.
