# Conciliador de pagos Sudcorp (prueba técnica)

Conciliador de cobros + avisos de pago firmados + base de datos. Enunciado: [docs/enunciado.md](docs/enunciado.md). Manual de usuario: [docs/manual-usuario.md](docs/manual-usuario.md).

## Cómo ejecutarlo (menos de 10 minutos)

Requisitos: Docker con Compose v2.

```bash
cp .env.example .env            # valores de ejemplo para desarrollo
docker compose up --build       # levanta la aplicación (puerto 8000) y PostgreSQL 16
```
Si el puerto 8000 está ocupado: `APP_PORT=8010 docker compose up --build`.

### Panel web

Abra **http://localhost:8000** (o el puerto de `APP_PORT`). Tiene dos solapas:

- **Parte 1 · Conciliación de cobros:** carga de `facturas.csv` y `pagos.csv` (o «Usar muestra»), descarga de los CSV de muestra, indicadores, totales por moneda, estado de cada factura, pagos sin factura, filas inválidas y exportación de `resultado.csv`.
- **Parte 2 · Avisos de pago:** flujo de verificación, formulario «Enviar un aviso» (cuerpo + firma, con los Avisos 1 y 3 de muestra), avisos recibidos con su resultado y su asiento contable.

El manual con capturas está en `/manual` (copia de [docs/manual-usuario.md](docs/manual-usuario.md)).

### Aplicación publicada (opcional)

Mismo `docker compose` en un VPS: http://31.97.253.21:8010 (manual en `/manual`). Es una instancia de demostración, sin autenticación y con la clave de prueba del enunciado; puede apagarse después de la evaluación.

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
| 2 Avisos (webhook) | Hecha: firma HMAC, duplicados en la base, asiento, registro de cada aviso |
| 3 Infraestructura | Hecha: Docker Compose y respuestas en [docs/respuestas.md](docs/respuestas.md) |
| 4 Soporte | Hecha: respuestas en [docs/respuestas.md](docs/respuestas.md) |
| 5 Explicación del código | Hecha: en [docs/respuestas.md](docs/respuestas.md) (archivo y función reales) |

### Parte 2: avisos de pago

Primero hay que cargar las facturas (los avisos se aplican sobre facturas ya cargadas por la Parte 1):
`curl -F facturas=@samples/facturas.csv -F pagos=@samples/pagos.csv http://localhost:8000/conciliar`

Se enviaron con `curl --data-binary` (envía los bytes exactos, sin reformatear) en este orden:
```bash
F1=a8e551e20f83ae7355dda46020063f2bd25b8f89227ff51ca001c8a7f6d89c30
F3=f8013a32cf5950d670224038755a7aa776ab9dfb526c30b54e828ec0467caaf5
# Aviso 1 y Aviso 2 (el mismo, otra vez)
curl -X POST localhost:8000/avisos -H "Content-Type: application/json" -H "X-Firma: $F1" --data-binary @samples/aviso1.json
curl -X POST localhost:8000/avisos -H "Content-Type: application/json" -H "X-Firma: $F1" --data-binary @samples/aviso1.json
# Aviso 3
curl -X POST localhost:8000/avisos -H "Content-Type: application/json" -H "X-Firma: $F3" --data-binary @samples/aviso3.json
curl localhost:8000/avisos        # lo guardado
```

| Aviso | HTTP | Respuesta real |
|---|---|---|
| 1 | 200 | `aceptado`; asiento: debe «Bancos / pasarela» 95.20, haber «Cuentas por cobrar clientes» 95.20; factura `EC-001-001-000104` → **Pagada** (cobrado 95.20, saldo 0.00) |
| 2 | 409 | `duplicado` («transacción ya procesada»); sin asiento ni cambio |
| 3 | 401 | `rechazado` («firma inválida»); sin pago ni cambio en `CO-FE-2047` |

Tras `docker compose restart app`, reenviar el Aviso 1 sigue dando `409 duplicado` (la unicidad la garantiza la base).
**Sobre el Aviso 3:** su firma corresponde al cuerpo con `"monto":760000`, no a `76000` (verificado con HMAC-SHA256 y la clave del enunciado), por eso se rechaza.

Supuestos de la Parte 2:
- «No registrar nada» ante firma inválida = ningún efecto de negocio (sin pago, asiento ni cambio de factura). El aviso rechazado sí queda en la tabla `aviso` como auditoría (el punto 4 pide guardar los rechazados) y **no consume** la transacción.
- Un aviso firmado con referencia inexistente o moneda distinta se rechaza (422) y tampoco consume la transacción.
- Estado `rechazado` en el aviso: se acepta sin asiento ni cambio de factura. `reembolso`: resta lo cobrado y el asiento es el inverso.
- Una transacción que ya vino en el CSV de la Parte 1 también cuenta como duplicado.
- Nombres de cuenta configurables (`CUENTA_DEBE`, `CUENTA_HABER`); la clave es `WEBHOOK_SECRET` (por entorno).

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

Claude Code (Sonnet 5.5): estructura Spec Kit, implementación y pruebas de las Partes 1 y 2, Docker y borrador de las Partes 3 y 4. Qué se corrigió de lo generado: ver Parte 5, punto 4, en [docs/respuestas.md](docs/respuestas.md).

## Pendiente conocido

- Respaldos, despliegue y Odoo (Parte 3) y soporte (Parte 4) son respuestas escritas: no se montó nada de eso.
- Sin autenticación de usuarios en la API (se describe en la Parte 3 como primer paso de producción); la instancia publicada tampoco la tiene.
- `app/api/manual.html` es una copia generada de `docs/manual-usuario.md`: si se edita el manual hay que regenerarla.
- No se midió el rendimiento con 10 000 pagos (el diseño es O(n), sin medición).
- Nota: `POST /conciliar` suma a los CSV los pagos que llegaron por aviso; el `resultado.csv` de la raíz se generó solo con los archivos del enunciado.
