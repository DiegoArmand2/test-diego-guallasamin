# Feature Specification: Conciliador de cobros

**Feature Branch**: `feat/001-conciliador-cobros`

**Created**: 2026-12-10

**Status**: Draft

**Input**: Parte 1 del enunciado (`docs/enunciado.md`): cruzar cobros de la pasarela con las facturas de tres empresas, dar estado a cada factura, listar pagos huérfanos, totalizar por moneda y exportar `resultado.csv`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Conciliar cobros contra facturas (Priority: P1)

La persona de finanzas entrega el archivo de facturas y el de pagos (los sube o la herramienta los lee de disco) y obtiene el estado de cada factura con su motivo cuando aplica, y los pagos que no corresponden a ninguna factura.

**Why this priority**: es el núcleo de la Parte 1; sin esto no hay entregable.

**Independent Test**: cargar `samples/facturas.csv` y `samples/pagos.csv` y comparar el estado de cada factura con la tabla de resultados esperados de esta spec.

**Acceptance Scenarios**:

1. **Given** una factura con un pago aprobado por el monto exacto y la misma moneda, **When** se concilia, **Then** la factura queda **Pagada**.
2. **Given** una factura con pagos aprobados que suman menos que su monto, **When** se concilia, **Then** queda **Pago parcial** y el saldo es la diferencia.
3. **Given** una factura sin pagos aprobados (sin pagos, o solo rechazados), **When** se concilia, **Then** queda **Pendiente**.
4. **Given** una factura cuyos pagos aprobados superan su monto, **When** se concilia, **Then** queda **Pago en exceso** y el saldo pendiente es 0.
5. **Given** un pago aprobado cuya moneda difiere de la de la factura, **When** se concilia, **Then** la factura queda **Observada** con motivo «moneda distinta» y ese pago no se aplica (no suma cobrado ni comisión).
6. **Given** un pago aprobado y un reembolso de igual monto sobre la misma factura, **When** se concilia, **Then** el reembolso resta lo cobrado y la factura queda **Pendiente** con cobrado 0.
7. **Given** la misma transacción repetida con idénticos datos, **When** se concilia, **Then** se cuenta una sola vez (monto y comisión).
8. **Given** un pago cuya referencia no existe entre las facturas, **When** se concilia, **Then** aparece en la lista de pagos sin factura y no afecta ningún total.
9. **Given** una referencia con espacios o distinta capitalización (`pe-f001-0333 `), **When** se concilia, **Then** se cruza con su factura como si estuviera bien escrita.

---

### User Story 2 - Totales por moneda (Priority: P1)

La persona de finanzas ve, por cada moneda, el total cobrado, el total de comisiones y el saldo pendiente por cobrar, sin mezclar monedas.

**Why this priority**: es parte explícita del entregable y valida el cálculo de la User Story 1.

**Independent Test**: con los archivos de muestra, los totales coinciden con la tabla de resultados esperados.

**Acceptance Scenarios**:

1. **Given** facturas en USD, COP y PEN, **When** se concilia, **Then** hay un bloque de totales por cada moneda presente y ninguno suma importes de otra.
2. **Given** una factura con pago en exceso, **When** se calcula el saldo, **Then** su aporte al saldo pendiente es 0 (no es negativo).

---

### User Story 3 - Exportar `resultado.csv` (Priority: P1)

La persona de finanzas descarga/genera `resultado.csv` con una fila por factura (estado, motivo, monto, cobrado, saldo, comisiones), los pagos sin factura y los totales por moneda.

**Why this priority**: es un entregable obligatorio, generado por la aplicación.

**Independent Test**: ejecutar la conciliación con la muestra y verificar que el archivo existe, se abre con una hoja de cálculo y repite los resultados mostrados.

**Acceptance Scenarios**:

1. **Given** una conciliación hecha, **When** se exporta, **Then** el archivo contiene todas las facturas, todos los pagos sin factura y los totales por moneda, con los mismos valores que la pantalla/respuesta.
2. **Given** nombres con tildes o comas (p. ej. «Lácteos del Valle Cía. Ltda.»), **When** se exporta, **Then** el archivo se lee correctamente (codificación y comillas correctas).

---

### User Story 4 - Datos sucios no rompen la herramienta (Priority: P2)

Los archivos reales traen errores; la herramienta los revisa antes de cruzar y los señala en lugar de fallar o ignorarlos en silencio.

**Why this priority**: se probará con otros archivos; la robustez decide si funciona con datos nuevos.

**Independent Test**: cargar archivos con filas malformadas y verificar que se informan y el resto se concilia.

**Acceptance Scenarios**:

1. **Given** una fila con monto no numérico, moneda vacía o estado desconocido, **When** se carga, **Then** la fila se reporta como inválida con su número de línea y motivo, y no se usa en los cálculos.
2. **Given** archivos con filas en blanco, espacios sobrantes, BOM o separador de línea distinto, **When** se carga, **Then** se leen igual.
3. **Given** un archivo sin las columnas requeridas, **When** se carga, **Then** se rechaza con un mensaje que nombra las columnas faltantes.
4. **Given** una factura repetida (misma clave), **When** se carga, **Then** se señala la duplicidad y la factura queda **Observada** con motivo.

### Edge Cases

- Dos transacciones **distintas** (IDs distintos) que cobran la misma factura por el monto completo: ambas cuentan y la factura queda **Pago en exceso** (no se presume duplicado lógico).
- Mismo ID de transacción con datos distintos: se cuenta solo la primera, y la factura queda **Observada** (motivo «transacción repetida con datos distintos»).
- Reembolso que deja el cobrado negativo: factura **Observada** («reembolso mayor al cobrado»).
- Reembolso o aprobado en moneda distinta a la de la factura: no se aplica y la factura queda **Observada**.
- Factura con monto 0 o negativo: **Observada** («monto inválido»).
- Estado de pago en mayúsculas o con espacios (`Aprobado `): se normaliza.
- Archivos vacíos (solo encabezado): resultado vacío sin error.
- Decimales con distinta escala (`1150`, `1150.0`, `1150.00`): equivalentes; sin errores de redondeo.
- Prioridad de estados cuando coinciden motivos: **Observada** prevalece sobre los demás.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST aceptar los archivos de facturas y pagos subidos por el usuario o leídos de ubicaciones configuradas.
- **FR-002**: El sistema MUST validar cabeceras y filas antes de cruzar, y reportar cada fila inválida con línea y motivo sin detener la conciliación del resto.
- **FR-003**: El sistema MUST normalizar referencias (sin espacios sobrantes, sin distinguir mayúsculas), monedas (mayúsculas), estados (minúsculas) y montos (decimales exactos).
- **FR-004**: El sistema MUST cruzar cada pago con su factura por referencia normalizada.
- **FR-005**: Solo los pagos `aprobado` MUST sumar cobrado y comisión; `reembolso` MUST restar su monto del cobrado de esa factura; `rechazado` MUST NOT contar.
- **FR-006**: Un pago MUST aplicarse solo a una factura de su misma moneda; si difiere, la factura MUST quedar Observada con el motivo y el pago MUST NOT aplicarse.
- **FR-007**: Una misma transacción MUST contarse una sola vez aunque aparezca repetida.
- **FR-008**: Cada factura MUST recibir exactamente uno de: Pagada, Pago parcial, Pendiente, Pago en exceso, Observada; si es Observada, MUST incluir el motivo.
- **FR-009**: El sistema MUST listar los pagos cuya referencia no corresponde a ninguna factura, con su transacción, monto y moneda.
- **FR-010**: El sistema MUST calcular por moneda: total cobrado, total de comisiones y saldo pendiente (suma de `max(0, monto − cobrado)` de las facturas no observadas por inconsistencias de importe; ver Assumptions).
- **FR-011**: El sistema MUST exportar `resultado.csv` con facturas, pagos sin factura y totales por moneda.
- **FR-012**: Los resultados MUST ser deterministas: el mismo par de archivos produce siempre el mismo resultado.
- **FR-013**: Ninguna regla MUST depender de valores concretos de los archivos de ejemplo (referencias, monedas, montos).

### Key Entities

- **Factura**: identificador, empresa, país, cliente, moneda, monto, fecha de emisión; resultado: estado, motivo, cobrado, saldo, comisiones.
- **Pago**: transacción, fecha, referencia, moneda, monto, estado (aprobado/rechazado/reembolso), comisión; resultado: aplicado / no aplicado y por qué.
- **Resultado de conciliación**: filas por factura, pagos sin factura, filas inválidas y totales por moneda.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con los archivos de muestra, el estado, cobrado y saldo de las 10 facturas coinciden al 100 % con la tabla de resultados esperados de abajo.
- **SC-002**: Con archivos distintos a los de muestra que ejercen cada regla (exceso, parcial, moneda cruzada, reembolso, duplicado, referencia mal escrita, sin factura), el 100 % de los casos recibe el estado esperado.
- **SC-003**: Un archivo con 10 000 pagos se concilia y exporta en menos de 5 segundos.
- **SC-004**: Ninguna fila inválida detiene la conciliación ni desaparece sin ser reportada.
- **SC-005**: Una persona sin conocimientos técnicos obtiene `resultado.csv` en menos de 2 minutos desde que tiene los dos archivos.

### Resultados esperados con la muestra (`samples/`)

| Factura | Estado | Cobrado | Saldo | Comisión | Nota |
|---|---|---|---|---|---|
| EC-001-001-000101 | Pendiente | 0.00 | 1150.00 | 34.50 | pago 1150 reembolsado |
| EC-001-001-000102 | Pagada | 480.50 | 0.00 | 14.42 | 200.00 + 280.50 |
| EC-001-001-000103 | Pendiente | 0.00 | 2300.00 | 0.00 | pago rechazado |
| EC-001-001-000104 | Pendiente | 0.00 | 95.20 | 0.00 | |
| CO-FE-2045 | Pagada | 3 850 000 | 0 | 115 500 | TX-90005 duplicado, cuenta una vez |
| CO-FE-2046 | Pago en exceso | 24 800 000 | 0 | 744 000 | TX-90006 y TX-90007 distintas |
| CO-FE-2047 | Pendiente | 0 | 760 000 | 0 | |
| PE-F001-0331 | Pagada | 5200.00 | 0.00 | 156.00 | |
| PE-F001-0332 | Observada | 0.00 | 1890.40 | 0.00 | motivo: pago en USD, factura en PEN |
| PE-F001-0333 | Pagada | 9700.00 | 0.00 | 291.00 | referencia normalizada |

Pagos sin factura: `TX-90010` (PE-F001-0399, 640.00 PEN).

| Moneda | Total cobrado | Total comisiones | Saldo pendiente |
|---|---|---|---|
| USD | 480.50 | 48.92 | 3545.20 |
| COP | 28 650 000 | 859 500 | 760 000 |
| PEN | 14 900.00 | 447.00 | 1890.40 |

## Assumptions

- La comisión de un pago aprobado se conserva aunque luego se reembolse (la pasarela no la devuelve); el reembolso trae comisión 0.
- Las comisiones de pagos no aplicados (moneda distinta, sin factura, rechazados, duplicados) no se suman a los totales.
- Los pagos sin factura no entran a ningún total por moneda; se listan aparte.
- Dos IDs de transacción distintos son pagos distintos aunque tengan mismos importes; se señala el exceso, no se descarta ninguno.
- El saldo pendiente de una factura Observada es `max(0, monto − cobrado)` con lo realmente aplicado; el saldo pendiente de la moneda incluye todas las facturas de esa moneda.
- Se concilia por lote (un par de archivos a la vez); el historial de conciliaciones y la integración con los avisos en vivo (Parte 2) quedan fuera de esta spec.
- Las monedas son las que traigan los archivos; no hay conversión entre monedas.
- Los archivos están en UTF-8 (con o sin BOM), separados por comas.
