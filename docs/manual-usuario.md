# Manual de usuario: Conciliador de pagos Sudcorp

Este manual explica cómo usar la solución en cada una de las cinco partes de la prueba técnica.
Las Partes 1 y 2 son la aplicación (se usa en el navegador o con `curl`); las Partes 3, 4 y 5 son respuestas escritas.

## 0. Antes de empezar

**Requisito:** Docker con Compose v2.

```bash
cp .env.example .env          # valores de ejemplo para desarrollo
docker compose up --build     # levanta la aplicación y PostgreSQL 16
```

- Abra **http://localhost:8000** (o el puerto definido en `APP_PORT` dentro de `.env`; si el 8000 está ocupado, use otro, p. ej. 8010).
- Compruebe que está viva: `curl http://localhost:8000/salud` → `{"estado":"ok"}`.
- Para empezar con la base vacía: `docker compose down -v` y volver a levantar.
- Para apagar: `docker compose down` (los datos se conservan).


![Panel al abrirlo: solapa Parte 1 sin resultados](img/01-parte1-inicio.png)

El panel tiene dos solapas, una por cada parte de la aplicación, y enlaces arriba a la documentación de la API (`/docs`), al `resultado.csv` y al estado. También se puede abrir directamente `/#parte1` o `/#parte2`; con el teclado, las flechas ← y → cambian de solapa.

---

## 1. Parte 1: conciliador de cobros

**Para qué sirve:** cruza los pagos con las facturas, asigna un estado a cada factura y calcula los totales por moneda.

### Cómo usarlo en el panel (solapa «Parte 1 · Conciliación de cobros»)

1. Elija `facturas.csv` y `pagos.csv` con los selectores de archivo y pulse **Conciliar**.
   - Para probar sin archivos propios: **Usar muestra**, o descargue los de ejemplo con los botones `facturas.csv` y `pagos.csv` de «Archivos de muestra».
2. Revise el resultado:
   - **Indicadores:** facturas, pagadas, con observación, pagos sin factura y filas inválidas.
   - **Facturas por estado** (gráfico) y **Totales por moneda**: cobrado, comisiones y saldo pendiente. Nunca se mezclan monedas.
   - **Estado de cada factura:** monto, cobrado, saldo, comisión, estado y motivo si es *Observada*.
   - **Pagos sin factura:** pagos cuya referencia no existe en las facturas.
   - **Filas inválidas:** archivo, línea y motivo de cada fila que no se pudo leer; no detienen la conciliación.
3. Pulse **Exportar resultado.csv** para descargar el resultado (el archivo lo genera la aplicación).

![Resultado de la conciliación con los archivos de muestra: indicadores, estados y totales por moneda](img/02-parte1-resultado.png)

![Tabla «Estado de cada factura»](img/03-parte1-facturas.png)

![Subsolapa «Pagos sin factura»](img/04-parte1-sin-factura.png)


### Cómo usarlo sin el panel

```bash
curl -F facturas=@samples/facturas.csv -F pagos=@samples/pagos.csv http://localhost:8000/conciliar
curl http://localhost:8000/resultado.csv -o resultado.csv
```

Sin Docker (Python 3.12): `pip install -e .` y
`python -m app.cli conciliar samples/facturas.csv samples/pagos.csv -o resultado.csv`.

### Formato de los archivos

- `facturas.csv`: `factura,empresa,pais,cliente,moneda,monto,fecha_emision`.
- `pagos.csv`: `transaccion,fecha,referencia,moneda,monto,estado,comision`.
- Las referencias se normalizan (espacios y mayúsculas): `pe-f001-0333 ` equivale a `PE-F001-0333`.

### Estados de factura

| Estado | Significado |
|---|---|
| Pagada | lo cobrado iguala el monto |
| Pago parcial | se cobró algo, pero menos que el monto |
| Pendiente | no se ha cobrado nada |
| Pago en exceso | se cobró más que el monto |
| Observada | hay un problema (p. ej. pago en otra moneda); el motivo se muestra al lado |

### Reglas que debe conocer

- Solo cuentan los pagos `aprobado`. El `reembolso` resta lo cobrado; el `rechazado` no cuenta.
- Un pago solo se aplica a una factura de la **misma moneda**.
- Una transacción repetida idéntica se cuenta una sola vez.
- Los pagos recibidos por aviso (Parte 2) también se suman al conciliar.
- Las decisiones sobre casos límite están en el README, sección «Parte 1: supuestos de negocio».

---

## 2. Parte 2: avisos de pago (webhook)

**Para qué sirve:** recibe avisos de pago firmados, evita procesar dos veces la misma transacción y guarda cada aviso con su resultado.

### Cómo se envía un aviso

Un aviso es un `POST /avisos` con el JSON en el cuerpo y la firma en el encabezado `X-Firma`. La firma es **HMAC-SHA256 en hexadecimal sobre los bytes exactos del cuerpo**, con la clave configurada en la variable `WEBHOOK_SECRET`. Si el cuerpo cambia aunque sea un espacio, la firma deja de valer.

### Desde el panel (solapa «Parte 2 · Avisos de pago»)

![Solapa Parte 2 antes de recibir avisos](img/05-parte2-inicio.png)


1. En «Enviar un aviso», pulse **Cargar Aviso 1** (o **Cargar Aviso 3**) para rellenar el cuerpo y la firma de muestra; también puede pegar su propio JSON y su firma.
2. Pulse **Enviar aviso**. Debajo aparece el código HTTP y la respuesta.
3. La tabla «Avisos recibidos» y los contadores (aceptados, duplicados, rechazados) se actualizan solos. Un aviso aceptado muestra el asiento contable y el nuevo estado de la factura.

![Aviso 1 cargado con su firma, listo para enviar](img/06-parte2-aviso-cargado.png)

![Respuesta HTTP 200: aviso aceptado](img/07-parte2-aceptado.png)

![Al enviarlo otra vez: HTTP 409, duplicado](img/08-parte2-duplicado.png)

![Aviso 3: HTTP 401, firma inválida](img/09-parte2-rechazado.png)

![Registro de avisos con su resultado y contadores](img/10-parte2-registro.png)


### Con curl

```bash
curl -X POST http://localhost:8000/avisos \
  -H "X-Firma: <hmac-sha256 hex del cuerpo>" \
  --data-binary @samples/aviso1.json
```

Use `--data-binary`, no `-d`, para que el cuerpo viaje sin modificar. Los avisos de prueba están en `samples/avisos.md`.

### Posibles respuestas

| Resultado | HTTP | Cuándo |
|---|---|---|
| aceptado | 200 | firma válida, transacción nueva y `aprobado`; se guarda el pago y se devuelve el asiento (cuenta, debe, haber) y el nuevo estado de la factura |
| duplicado | 409 | la transacción ya se procesó, también después de reiniciar la aplicación |
| rechazado | 401 | la firma no corresponde al cuerpo; no se crea ningún pago ni asiento |
| rechazado | 422 | contenido inválido, factura inexistente o moneda distinta; la transacción no se consume |
| rechazado | 413 | el cuerpo supera el tamaño máximo |

Todo aviso recibido queda registrado con su resultado, incluidos los de firma inválida (solo como auditoría). Se pueden consultar en el panel o con `curl http://localhost:8000/avisos`.

### Los tres avisos de prueba (en este orden)

1. **Aviso 1:** firma válida → aceptado; la factura `EC-001-001-000104` pasa a Pagada.
2. **Aviso 2:** el mismo contenido y la misma firma → duplicado.
3. **Aviso 3:** la firma entregada no corresponde al cuerpo (corresponde a `"monto":760000`, no a `76000`) → rechazado por firma inválida.

---

## 3. Parte 3: infraestructura y arquitectura

Son respuestas escritas, no una función de la aplicación. Están en [`docs/respuestas.md`](respuestas.md), sección «Parte 3»:

1. Cómo desplegar la solución para todo el grupo.
2. Respaldos.
3. Odoo o desarrollo propio.

---

## 4. Parte 4: soporte técnico

También son respuestas escritas, con pasos breves y numerados. Están en [`docs/respuestas.md`](respuestas.md), sección «Parte 4»:

1. Alta de una persona nueva mañana en Lima.
2. Computadora lenta en Quito que a veces no imprime.
3. Contabilidad hizo clic en un enlace sospechoso y puso su contraseña.

---

## 5. Parte 5: explicación del código

Explicación con archivo y función reales; está en [`docs/respuestas.md`](respuestas.md), sección «Parte 5»:

1. Cómo se conecta el backend con la base de datos.
2. Recorrido de un aviso de pago, incluida la verificación de la firma.
3. Cómo se decide el estado de una factura.
4. Uso de IA.

Si el código cambia, esas referencias de líneas deben revisarse de nuevo.

---

## 6. Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| «Puerto en uso» al levantar | Cambie `APP_PORT` en `.env` (p. ej. 8010) y vuelva a levantar. |
| El panel dice «Not Found» en una ruta | Abra la raíz `/`; las rutas de la API están en `/docs`. |
| Un aviso válido responde 401 | La firma no coincide con los bytes exactos del cuerpo o la clave `WEBHOOK_SECRET` es distinta; no reformatee el JSON. |
| Un aviso responde 409 | La transacción ya fue procesada; es el comportamiento esperado. |
| Quiero repetir la demo desde cero | `docker compose down -v` y luego `docker compose up --build`. |
| `/conciliar/muestra` responde 404 | Faltan los archivos de la carpeta `samples/` en el servidor. |
