# Tests — 001-conciliador-cobros

- **Feature**: specs/001-conciliador-cobros
- **Updated**: 2026-12-10
- **Corrida**: `pytest -v` con la base del compose (`TEST_DATABASE_URL`): 107 passed, 0 failed.

## Matriz AC → TC

| AC | Historia | Capa | Prueba | Archivo | Esperado | Estado | TC |
|----|----------|------|--------|---------|----------|--------|-----|
| US1-AC1 | US1 | unit | pagada con pago exacto | `tests/unit/test_conciliacion.py::test_pagada_parcial_pendiente_exceso` | Pagada | PASS | TC-CON-001 |
| US1-AC2 | US1 | unit | suma menor al monto | `tests/unit/test_conciliacion.py::test_pagada_parcial_pendiente_exceso` | Pago parcial, saldo = diferencia | PASS | TC-CON-002 |
| US1-AC3 | US1 | unit | sin pagos / solo rechazados | `test_conciliacion.py::test_pagada_parcial_pendiente_exceso`, `::test_rechazado_no_cuenta` | Pendiente | PASS | TC-CON-003 |
| US1-AC4 | US1 | unit | cobrado > monto | `test_conciliacion.py::test_pagada_parcial_pendiente_exceso` | Pago en exceso, saldo 0 | PASS | TC-CON-004 |
| US1-AC5 | US1 | unit | moneda distinta | `test_conciliacion.py::test_moneda_distinta_observada_y_no_aplica` | Observada con motivo, pago no aplicado | PASS | TC-CON-005 |
| US1-AC6 | US1 | unit | reembolso | `test_conciliacion.py::test_reembolso_resta` | Pendiente, cobrado 0 | PASS | TC-CON-006 |
| US1-AC7 | US1 | unit | transacción repetida | `test_conciliacion.py::test_transaccion_repetida_cuenta_una_vez` | se cuenta una vez (monto y comisión) | PASS | TC-CON-007 |
| US1-AC8 | US1 | unit | pago sin factura | `test_conciliacion.py::test_pago_sin_factura_no_afecta_totales` | listado aparte, sin afectar totales | PASS | TC-CON-008 |
| US1-AC9 | US1 | unit | referencia con espacios/mayúsculas | `tests/unit/test_normalizacion.py::test_referencia_sin_espacios_y_en_mayusculas`, `test_extremo_a_extremo.py::test_muestra_del_enunciado` (PE-F001-0333) | cruza con su factura | PASS | TC-CON-009 |
| US2-AC1 | US2 | unit | totales por moneda | `test_conciliacion.py::test_totales_por_moneda_sin_mezclar_y_saldo_no_negativo`, `test_extremo_a_extremo.py::test_muestra_del_enunciado` | un bloque por moneda sin mezclar | PASS | TC-CON-010 |
| US2-AC2 | US2 | unit | saldo con exceso | `test_conciliacion.py::test_totales_por_moneda_sin_mezclar_y_saldo_no_negativo` | aporta 0 al saldo | PASS | TC-CON-011 |
| US3-AC1 | US3 | unit | exportación completa | `test_extremo_a_extremo.py::test_exportacion_repite_todos_los_resultados` | 10 facturas, 1 sin factura, totales iguales | PASS | TC-CON-012 |
| US3-AC2 | US3 | unit | tildes y comas | `test_extremo_a_extremo.py::test_exportacion_con_tildes_y_secciones` | legible (BOM, comillas) | PASS | TC-CON-013 |
| US4-AC1 | US4 | unit | fila inválida con línea | `tests/unit/test_lectura.py::test_pago_invalido_se_reporta_con_linea` (6 casos), `test_extremo_a_extremo.py::test_archivos_distintos_a_los_del_enunciado` | reportada con línea y motivo; el resto se concilia | PASS | TC-CON-014 |
| US4-AC2 | US4 | unit | BOM, blancos | `test_lectura.py::test_bom_y_filas_en_blanco`, `::test_solo_encabezado` | se leen igual | PASS | TC-CON-015 |
| US4-AC3 | US4 | unit+api | columnas faltantes | `test_lectura.py::test_columnas_faltantes`, `tests/api/test_conciliar.py::test_conciliar_columnas_faltantes_422` | rechazo con columnas | PASS | TC-CON-016 |
| US4-AC4 | US4 | unit | factura repetida | `test_conciliacion.py::test_factura_repetida_y_monto_invalido_observadas` | Observada con motivo | PASS | TC-CON-017 |

Cubren además los casos de borde de la spec: IDs distintos con mismo importe (`test_ids_distintos_mismo_importe_son_exceso`), mismo ID con datos distintos (`test_mismo_id_con_datos_distintos_observada`), reembolso mayor al cobrado (`test_reembolso_mayor_al_cobrado_observada`), prioridad de Observada (`test_observada_prevalece_sobre_exceso`), decimales equivalentes y montos inválidos (`test_normalizacion.py`), API (`test_conciliar.py::test_conciliar_200`, `::test_resultado_csv_404_y_luego_200`) y persistencia sin duplicar (`tests/integration/test_repositorio.py`).

## Gaps

| AC | Motivo (sin inventar datos) |
|----|-----------------------------|
| SC-003 (10 000 pagos en < 5 s) | No hay prueba de rendimiento automatizada; el diseño es O(n) pero **no se midió**. |
| SC-005 (persona sin conocimientos técnicos obtiene el CSV en < 2 min) | Criterio de usabilidad: requiere validación humana. |

## Cómo correr

    pytest                                  # unit + api (la integración se omite sin base)
    TEST_DATABASE_URL=postgresql://… pytest # incluye integración (base con db/init.sql aplicado)

Siguiente: `/verify`.
