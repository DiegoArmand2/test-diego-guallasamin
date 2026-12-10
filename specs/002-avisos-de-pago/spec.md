# Feature Specification: Recepción de avisos de pago

**Feature Branch**: `feat/002-avisos-de-pago`

**Created**: 2026-12-10

**Status**: Draft

**Input**: Parte 2 del enunciado (`docs/enunciado.md`): la pasarela avisa cada pago en el momento por HTTP; el aviso trae el cuerpo JSON y su firma en el encabezado `X-Firma`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Aceptar un aviso válido y ver su efecto contable (Priority: P1)

La pasarela envía un aviso de pago firmado. Si la firma es correcta, la transacción es nueva y el pago está aprobado, el sistema responde que lo **aceptó**, muestra el **asiento contable** (cuenta, debe, haber) y el **nuevo estado de la factura**.

**Why this priority**: es el camino principal de la Parte 2 y lo que se demuestra con el Aviso 1.

**Independent Test**: con las facturas de `samples/` ya cargadas, enviar el Aviso 1 de `samples/avisos.md`; la respuesta es «aceptado», con asiento por 95.20 USD y la factura EC-001-001-000104 en **Pagada**.

**Acceptance Scenarios**:

1. **Given** una factura Pendiente por 95.20 USD y un aviso aprobado por 95.20 USD con firma válida, **When** llega, **Then** el resultado es **aceptado**, el asiento tiene un debe y un haber por 95.20 y la factura pasa a **Pagada**.
2. **Given** una factura de 1000 y un aviso válido aprobado por 400, **When** llega, **Then** el resultado es aceptado y la factura queda **Pago parcial** con saldo 600.
3. **Given** un aviso válido que supera el saldo, **When** llega, **Then** es aceptado y la factura queda **Pago en exceso**.
4. **Given** un aviso aceptado, **When** se concilia de nuevo (Parte 1) o se pide el estado, **Then** el pago aparece aplicado con las mismas reglas de negocio de la Parte 1.

---

### User Story 2 - Rechazar avisos con firma inválida (Priority: P1)

Un aviso cuya firma no corresponde al cuerpo recibido (alterado, firmado con otra clave o sin firma) se rechaza y no tiene ningún efecto de negocio.

**Why this priority**: es el control de seguridad del endpoint; se demuestra con el Aviso 3.

**Independent Test**: enviar el Aviso 3 tal como está en `samples/avisos.md`; responde «rechazado», no cambia ninguna factura y no se crea ningún pago.

**Acceptance Scenarios**:

1. **Given** el Aviso 3 (su firma corresponde a `monto 760000`, el cuerpo dice `76000`), **When** llega, **Then** es **rechazado** por firma inválida, sin asiento ni cambio en la factura CO-FE-2047.
2. **Given** un aviso sin encabezado de firma o con una firma que no es hexadecimal, **When** llega, **Then** es rechazado.
3. **Given** un aviso rechazado por firma, **When** después llega el mismo contenido correctamente firmado, **Then** se acepta (la transacción no quedó consumida por el rechazo).
4. **Given** el mismo cuerpo con un espacio o un cambio de orden en el JSON, **When** llega con la firma del original, **Then** es rechazado (la firma cubre los bytes exactos).

---

### User Story 3 - No procesar dos veces la misma transacción (Priority: P1)

Si el mismo aviso llega otra vez (reintento de la pasarela), se responde **duplicado** y no se vuelve a aplicar, aunque la aplicación se haya reiniciado entre ambos.

**Why this priority**: evita cobrar dos veces; se demuestra con el Aviso 2.

**Independent Test**: enviar el Aviso 1, luego el Aviso 2 (idéntico) → «duplicado»; reiniciar la aplicación y reenviar → sigue «duplicado»; la factura no cambia.

**Acceptance Scenarios**:

1. **Given** el Aviso 1 ya aceptado, **When** llega el Aviso 2 (mismo contenido y firma), **Then** el resultado es **duplicado**, sin asiento nuevo y sin cambio de estado.
2. **Given** un aviso aceptado y la aplicación reiniciada, **When** llega de nuevo, **Then** sigue siendo duplicado.
3. **Given** una transacción que ya vino en el archivo de pagos de la Parte 1 (p. ej. `TX-90001`), **When** llega un aviso válido con ese identificador, **Then** es **duplicado**.
4. **Given** dos avisos idénticos que llegan casi a la vez, **When** se procesan, **Then** uno es aceptado y el otro duplicado (nunca dos aceptados).

---

### User Story 4 - Guardar cada aviso y su resultado (Priority: P1)

Cada aviso recibido —sea cual sea su desenlace— queda guardado con su contenido, su firma, la fecha de recepción y su resultado (aceptado, duplicado o rechazado) y el motivo.

**Why this priority**: es el cuarto requisito explícito y permite auditar lo ocurrido.

**Independent Test**: enviar los tres avisos de prueba en orden; la base contiene tres registros con resultados aceptado, duplicado y rechazado.

**Acceptance Scenarios**:

1. **Given** los avisos 1, 2 y 3 enviados en orden, **When** se consulta lo guardado, **Then** hay tres registros: aceptado, duplicado, rechazado, cada uno con su motivo.
2. **Given** un aviso rechazado, **When** se guarda, **Then** queda como registro de auditoría pero **no** crea pago, asiento ni cambio de factura.
3. **Given** la aplicación reiniciada, **When** se consultan los avisos, **Then** siguen todos ahí.

---

### User Story 5 - Avisos válidos que no se pueden aplicar (Priority: P2)

Un aviso bien firmado pero que no se puede aplicar (factura inexistente, moneda distinta, contenido incompleto, monto inválido) se rechaza con un motivo claro y sin efecto de negocio.

**Why this priority**: se probará con otros avisos; la robustez decide si funciona con datos nuevos.

**Independent Test**: enviar avisos firmados con referencia inexistente, moneda distinta y campos faltantes; cada uno responde rechazado con su motivo.

**Acceptance Scenarios**:

1. **Given** un aviso firmado con referencia que no existe, **When** llega, **Then** es rechazado («factura no encontrada») y la transacción no queda consumida.
2. **Given** un aviso firmado en moneda distinta a la de la factura, **When** llega, **Then** es rechazado («moneda distinta») y no se aplica.
3. **Given** un aviso firmado que no es JSON, o sin `transaccion`, `referencia`, `moneda`, `monto` o `estado`, o con monto no numérico, **When** llega, **Then** es rechazado («aviso inválido» con el detalle).
4. **Given** un aviso firmado con estado `rechazado`, **When** llega, **Then** se acepta como recibido, sin asiento y sin cambiar la factura.
5. **Given** un aviso firmado con estado `reembolso`, **When** llega para una factura con cobros, **Then** se acepta, resta lo cobrado y el asiento es el inverso del de un cobro.

### Edge Cases

- Referencia con mayúsculas/minúsculas o espacios distintos: se normaliza igual que en la Parte 1.
- Firma en mayúsculas o minúsculas hexadecimales: ambas válidas si corresponden al cuerpo.
- Cuerpo vacío o enorme: rechazado sin intentar procesarlo (límite de tamaño).
- Aviso válido y aprobado para una factura ya Pagada: aceptado y la factura pasa a **Pago en exceso**.
- Se aplica la misma transacción en dos facturas: imposible, la transacción es única.
- Fallo de la base de datos a mitad del proceso: no queda un pago aplicado sin su registro de aviso, ni al revés.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST exponer un servicio que reciba por HTTP POST el aviso (JSON en el cuerpo) y su firma en el encabezado `X-Firma`.
- **FR-002**: El sistema MUST calcular la firma HMAC-SHA256 (hexadecimal) sobre los bytes exactos recibidos con la clave secreta configurada por entorno y compararla de forma segura; si no coincide, MUST rechazar el aviso.
- **FR-003**: Un aviso rechazado por firma MUST NOT crear pagos, asientos ni cambiar facturas, y MUST NOT consumir el identificador de transacción.
- **FR-004**: El sistema MUST detectar el aviso de una transacción ya procesada (por aviso previo aceptado o por un pago ya cargado) y responder **duplicado**, sin efecto de negocio; la detección MUST sobrevivir a reinicios y a avisos concurrentes.
- **FR-005**: Para un aviso válido, nuevo y `aprobado`, el sistema MUST responder **aceptado** con el asiento contable (cuenta, debe, haber) y el nuevo estado de la factura, calculado con las reglas de la Parte 1.
- **FR-006**: El asiento de un cobro MUST estar balanceado (suma del debe = suma del haber = monto); el de un reembolso MUST ser el inverso. Los nombres de cuenta se configuran, no se escriben en el código.
- **FR-007**: El sistema MUST guardar cada aviso recibido (contenido, firma, fecha de recepción, resultado y motivo), incluidos los rechazados y los duplicados.
- **FR-008**: Un aviso bien firmado que no pueda aplicarse (factura inexistente, moneda distinta, contenido inválido) MUST ser rechazado con motivo y sin consumir la transacción.
- **FR-009**: El pago aceptado MUST guardarse de forma que la conciliación de la Parte 1 lo tome en cuenta (mismo origen de datos).
- **FR-010**: Un aviso con estado `rechazado` MUST aceptarse como recibido sin asiento ni cambio de factura; uno con estado `reembolso` MUST restar lo cobrado.
- **FR-011**: La respuesta MUST indicar de forma inequívoca el resultado (aceptado, duplicado o rechazado) y el motivo cuando corresponda, y usar un código HTTP distinto para cada caso.
- **FR-012**: El sistema MUST rechazar cuerpos que superen un tamaño máximo configurable.

### Key Entities

- **Aviso**: contenido recibido, firma recibida, fecha de recepción, resultado (aceptado/duplicado/rechazado), motivo, transacción (si se pudo leer).
- **Asiento contable**: transacción, líneas (cuenta, debe, haber), moneda; solo se muestra y se guarda para avisos aceptados con asiento.
- **Pago** (de la Parte 1): se reutiliza; los avisos aceptados lo crean con origen «aviso».
- **Factura** (de la Parte 1): su estado se recalcula con los pagos incluyendo el aviso.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Enviando en orden los tres avisos de prueba (con las facturas de muestra cargadas), los resultados son aceptado, duplicado y rechazado en el 100 % de las corridas.
- **SC-002**: Tras reiniciar la aplicación, el 100 % de los avisos ya aceptados que se reenvían se detectan como duplicados.
- **SC-003**: De 100 envíos simultáneos del mismo aviso válido, exactamente 1 es aceptado y 99 duplicados.
- **SC-004**: Ningún aviso con firma inválida (probado con 10 variantes: cuerpo alterado, espacio extra, otra clave, sin firma, firma truncada…) modifica una factura ni crea un pago.
- **SC-005**: Cada uno de los avisos recibidos en una prueba aparece exactamente una vez en lo guardado, con su resultado.
- **SC-006**: Una persona revisora identifica el resultado de un aviso y su motivo en menos de 10 segundos leyendo la respuesta.

## Assumptions

- «No registrar nada» ante firma inválida se interpreta como **ningún efecto de negocio** (sin pago, asiento ni cambio de factura); el aviso rechazado sí queda como registro de auditoría porque el punto 4 pide guardar los rechazados. Se declara en el README.
- Los avisos se aplican sobre las facturas ya cargadas por la Parte 1 (`/conciliar`); sin facturas cargadas, un aviso válido se rechaza por «factura no encontrada». El README indica cargar la muestra antes de enviar los avisos.
- El Aviso 3 del enunciado tiene una firma que corresponde a `monto 760000`, no a `76000`; se espera **rechazado** (hallazgo verificado y documentado en `.claude/memoria/hallazgos-datos.md`).
- El aviso no trae comisión: el asiento es de dos líneas (cobro contra cuentas por cobrar); las comisiones se manejan en la conciliación por archivo.
- Cuentas por defecto: debe «Bancos / pasarela», haber «Cuentas por cobrar clientes»; configurables.
- La clave de la pasarela proviene del entorno; la de prueba del enunciado es ficticia.
- La rotación de claves, la autenticación de usuarios y la consulta por pantalla de los avisos quedan fuera del alcance.
