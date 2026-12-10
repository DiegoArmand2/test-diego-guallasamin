# Implementation Plan: Recepción de avisos de pago

**Branch**: `feat/002-avisos-de-pago` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

Endpoint `POST /avisos` que lee el **cuerpo crudo** y el encabezado `X-Firma`, verifica HMAC-SHA256 (`hmac.compare_digest`), y en **una sola
transacción de PostgreSQL** decide el resultado (aceptado / duplicado / rechazado), inserta el pago (idempotencia con `UNIQUE(transaccion)` +
`ON CONFLICT DO NOTHING`) y guarda el aviso. Para los aceptados devuelve el asiento contable y el nuevo estado de la factura, calculado con
`domain.conciliacion.conciliar` (las mismas reglas de la Parte 1) sobre los pagos de esa factura.

## Technical Context

**Language/Version**: Python 3.12 (igual que la Parte 1)
**Primary Dependencies**: FastAPI, psycopg 3 (+pool); sin dependencias nuevas (`hmac`, `hashlib`, `json` de la biblioteca estándar)
**Storage**: PostgreSQL 16; tabla nueva `aviso`; se reutilizan `factura` y `pago`
**Testing**: pytest — unit (firma, parseo, asiento, caso de uso con repositorio falso), API (TestClient), integración (base real: concurrencia y reinicio)
**Target Platform**: contenedores (`docker compose up --build`)
**Project Type**: web-service (ampliación del existente)
**Performance Goals**: respuesta < 200 ms por aviso; 100 avisos idénticos simultáneos → 1 aceptado + 99 duplicados
**Constraints**: firma sobre bytes exactos; clave por entorno; nada de efecto de negocio si la firma es inválida; cuerpo máx. configurable
**Scale/Scope**: cientos de avisos por minuto; una factura se bloquea (`FOR UPDATE`) solo durante su transacción

## Constitution Check

| Principio | Cumplimiento |
|---|---|
| 1 El enunciado manda | spec derivada de la Parte 2; interpretación de «no registrar nada» declarada |
| 2 Funcionando a medias | Parte 1 intacta; la Parte 2 solo añade rutas/tablas |
| 3 Datos distintos | reglas generales (no dependen de TX-9001x); pruebas con avisos propios firmados en el test |
| 4 `Decimal` | monto del JSON se parsea con `Decimal` (`parse_float=Decimal`), nunca `float` |
| 5 Idempotencia en la base | `uq_pago_transaccion` + `ON CONFLICT DO NOTHING`; sobrevive a reinicios |
| 6 Webhook seguro | HMAC sobre bytes crudos, `compare_digest`, clave `WEBHOOK_SECRET` por entorno |
| 7 Backend + base | misma app y misma base del compose |
| 8 Explicable | archivos y funciones fijados abajo para la Parte 5 |
| 9 Reglas en dominio | firma, parseo y asiento en `app/domain`; transacción orquestada en `application` |

Sin violaciones.

## Project Structure

### Documentation
```text
specs/002-avisos-de-pago/
├── plan.md  research.md  data-model.md  quickstart.md
└── contracts/api.md
```

### Source Code (nuevo = ★, modificado = ✎)
```text
app/
├── config.py                    ✎ cuentas contables, tamaño máximo del aviso
├── domain/
│   ├── firma.py                 ★ calcular_firma(), firma_valida()  (HMAC-SHA256, compare_digest)
│   ├── aviso.py                 ★ AvisoPago, parsear_aviso() -> AvisoInvalido
│   └── asiento.py               ★ Asiento, LineaAsiento, generar_asiento()
├── application/
│   └── recibir_aviso.py         ★ recibir_aviso(): orquesta firma -> parseo -> duplicado -> factura -> pago -> estado -> aviso
├── infrastructure/
│   └── repositorio_avisos.py    ★ sesión transaccional: pago_existe, factura_bloqueada, insertar_pago, pagos_de, guardar_aviso
└── api/
    └── main.py                  ✎ POST /avisos (Request.body crudo), mapeo resultado -> código HTTP
db/init.sql                      ✎ tabla `aviso`
tests/{unit,api,integration}/    ★ test_firma, test_aviso, test_asiento, test_recibir_aviso, test_avisos_api, test_avisos_bd
```

**Structure Decision**: mismo esquema por capas. El caso de uso depende de un puerto (`SesionAvisos`) con la transacción; la implementación PostgreSQL vive en `infrastructure`, y las pruebas usan un repositorio en memoria que cumple el mismo contrato.

## Flujo del aviso (`application/recibir_aviso.py::recibir_aviso`)

1. Tamaño > máximo → rechazado (413), se guarda truncado.
2. `firma_valida(secreto, cuerpo, firma)` → si no: rechazado «firma inválida» (401). Sin tocar `pago` ni `factura`.
3. `parsear_aviso(cuerpo)` → si no: rechazado «aviso inválido: …» (422).
4. Abrir sesión (transacción). Si `pago_existe(transaccion)` → duplicado (409).
5. `factura_bloqueada(referencia)` (`SELECT … FOR UPDATE`); no existe → rechazado; moneda distinta (aprobado/reembolso) → rechazado.
6. `insertar_pago(...)` con `ON CONFLICT DO NOTHING`; si no inserta (carrera) → duplicado.
7. Estado nuevo: `conciliar([factura], pagos_de(referencia))`; asiento: `generar_asiento` (cobro / reembolso inverso / ninguno para `rechazado`).
8. `guardar_aviso(...)` con resultado y motivo; la transacción confirma (pago + aviso atómicos). Los rechazados y duplicados también se guardan.
