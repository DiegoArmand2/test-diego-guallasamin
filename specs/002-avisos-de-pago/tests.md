# Tests — 002-avisos-de-pago

- **Feature**: specs/002-avisos-de-pago
- **Updated**: 2026-12-10
- **Corrida**: `pytest -v` con la base del compose (`TEST_DATABASE_URL`): 107 passed, 0 failed.

## Matriz AC → TC

| AC | Historia | Capa | Prueba | Archivo | Esperado | Estado | TC |
|----|----------|------|--------|---------|----------|--------|-----|
| US1-AC1 | US1 | unit+api | aceptado, asiento, Pagada | `tests/unit/test_recibir_aviso.py::test_aceptado_pagada_con_asiento`, `tests/api/test_avisos_api.py::test_aceptado_200_con_asiento_y_estado` | aceptado, asiento balanceado, Pagada | PASS | TC-WEB-001 |
| US1-AC2 | US1 | unit | parcial | `test_recibir_aviso.py::test_parcial_y_exceso` | Pago parcial | PASS | TC-WEB-002 |
| US1-AC3 | US1 | unit | exceso | `test_recibir_aviso.py::test_parcial_y_exceso` | Pago en exceso | PASS | TC-WEB-003 |
| US1-AC4 | US1 | unit+api+bd | coherente con la Parte 1 | `test_recibir_aviso.py::test_estado_coherente_con_pagos_ya_cargados`, `tests/api/test_conciliar.py::test_conciliar_incluye_pagos_llegados_por_aviso`, `tests/integration/test_avisos_bd.py::test_conciliar_incluye_el_pago_aceptado_por_aviso` | `/conciliar` incluye el pago del aviso | PASS | TC-WEB-004 |
| US2-AC1 | US2 | unit | Aviso 3 del enunciado | `tests/unit/test_firma.py::test_aviso_3_del_enunciado_no_coincide_con_su_cuerpo`, `::test_la_firma_del_aviso_3_corresponde_a_monto_760000`, `test_recibir_aviso.py::test_registro_de_los_tres_avisos` | rechazado por firma, sin efecto | PASS | TC-WEB-005 |
| US2-AC2 | US2 | unit+api | sin firma / no hex | `test_recibir_aviso.py::test_sin_firma_o_mal_formada` (4), `test_avisos_api.py::test_firma_invalida_401_y_sin_firma_401` | rechazado 401 | PASS | TC-WEB-006 |
| US2-AC3 | US2 | unit | rechazo no consume la transacción | `test_recibir_aviso.py::test_firma_invalida_no_tiene_efecto_y_no_consume_la_transaccion` | luego se acepta | PASS | TC-WEB-007 |
| US2-AC4 | US2 | unit | espacio/orden distinto | `test_firma.py::test_variantes_invalidas` (10), `::test_reordenar_el_json_rompe_la_firma`, `test_recibir_aviso.py::test_firma_con_otra_clave_y_cuerpo_alterado` | rechazado | PASS | TC-WEB-008 |
| US3-AC1 | US3 | unit+api | duplicado por aviso previo | `test_recibir_aviso.py::test_duplicado_por_aviso_previo`, `test_avisos_api.py::test_duplicado_409` | duplicado 409 | PASS | TC-WEB-009 |
| US3-AC2 | US3 | bd | tras reinicio | `tests/integration/test_avisos_bd.py::test_aceptado_luego_duplicado_aunque_se_reinicie` | sigue duplicado (pool nuevo) | PASS | TC-WEB-010 |
| US3-AC3 | US3 | unit | ya venía en el CSV | `test_recibir_aviso.py::test_duplicado_por_pago_ya_cargado_por_csv` | duplicado | PASS | TC-WEB-011 |
| US3-AC4 | US3 | bd | 100 simultáneos | `test_avisos_bd.py::test_cien_avisos_identicos_simultaneos_uno_aceptado` | 1 aceptado + 99 duplicados | PASS | TC-WEB-012 |
| US4-AC1 | US4 | unit | tres registros | `test_recibir_aviso.py::test_registro_de_los_tres_avisos`, `test_avisos_api.py::test_listar_avisos` | aceptado, duplicado, rechazado con motivo | PASS | TC-WEB-013 |
| US4-AC2 | US4 | bd | rechazado sin pago | `test_avisos_bd.py::test_firma_invalida_se_registra_sin_pago` | auditoría sin pago | PASS | TC-WEB-014 |
| US4-AC3 | US4 | bd | persisten tras reinicio | `test_avisos_bd.py::test_aceptado_luego_duplicado_aunque_se_reinicie` (lee `aviso` con un pool nuevo) | siguen ahí | PASS | TC-WEB-015 |
| US5-AC1 | US5 | unit | factura no encontrada | `test_recibir_aviso.py::test_factura_no_encontrada_no_consume_la_transaccion` | rechazado, no consume | PASS | TC-WEB-016 |
| US5-AC2 | US5 | unit | moneda distinta | `test_recibir_aviso.py::test_moneda_distinta_rechazada` | rechazado | PASS | TC-WEB-017 |
| US5-AC3 | US5 | unit+api | contenido inválido | `test_recibir_aviso.py::test_contenido_invalido_firmado` (3), `tests/unit/test_aviso.py::test_aviso_invalido` (12), `test_avisos_api.py::test_rechazo_de_contenido_422_y_tamano_413` | rechazado 422 | PASS | TC-WEB-018 |
| US5-AC4 | US5 | unit | estado `rechazado` | `test_recibir_aviso.py::test_estado_rechazado_se_acepta_sin_asiento_ni_cambio` | aceptado sin asiento | PASS | TC-WEB-019 |
| US5-AC5 | US5 | unit | reembolso | `test_recibir_aviso.py::test_reembolso_resta_y_asiento_inverso`, `tests/unit/test_asiento.py` | resta y asiento inverso | PASS | TC-WEB-020 |

Casos de borde cubiertos además: cuerpo crudo con espacios firmado tal cual (`test_avisos_api.py::test_cuerpo_crudo_con_espacios_se_firma_tal_cual`), tamaño máximo 413 (`test_recibir_aviso.py::test_aviso_demasiado_grande`), firma en mayúsculas (`test_firma.py::test_acepta_hex_en_mayusculas_y_espacios_de_borde`) y **fallo a mitad con base real**: el pago se revierte (`test_avisos_bd.py::test_si_falla_el_registro_no_queda_el_pago`).

## Gaps

| AC | Motivo (sin inventar datos) |
|----|-----------------------------|
| SC-006 (revisor identifica el resultado en < 10 s) | Criterio de usabilidad: validación humana. |
| Prueba de las 10 variantes de SC-004 contra el endpoint HTTP | Se cubren en `test_firma.py` (nivel de función) y 4 en el caso de uso; no hay las 10 por HTTP. |

## Cómo correr

    pytest
    TEST_DATABASE_URL=postgresql://… pytest   # incluye concurrencia y reinicio con la base real

Siguiente: `/verify`.

## Verify (2026-12-10)

```text
QUALITY GATE: PASS
Cobertura: 20/20 ACs con prueba (2 criterios de usabilidad sin automatizar)
Linter ok (ruff check y format) | Pruebas 107 pasan (incluye base real)
Docker desde cero: ok
Avisos 1/2/3: aceptado (Pagada) / duplicado 409 / rechazado 401; tras reiniciar, el 1 sigue 409
```
