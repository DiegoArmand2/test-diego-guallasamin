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

Las Partes 3, 4 y 5 son respuestas escritas; se reproducen aquí completas (también están en [`docs/respuestas.md`](https://github.com/DiegoArmand2/test-diego-guallasamin/blob/main/docs/respuestas.md)).

## 3. Parte 3: infraestructura y arquitectura

### 1. Despliegue para el grupo

Lo alojaría en la nube, en una región de Sudamérica, y no en un servidor propio. Con una sola persona de tecnología no tiene sentido ocuparse de hardware, energía y parches de un servidor físico. Como el grupo ya usa Microsoft 365, me inclino por Azure (la región de Brasil es la más cercana), porque así el inicio de sesión de la aplicación sale de la misma cuenta que ya usan para el correo. Pondría la aplicación en contenedores y la base de datos como PostgreSQL administrado, para que los parches y los respaldos los haga el proveedor.

Para el acceso, lo primero es que todo vaya por HTTPS, con certificado automático y redirección desde HTTP. Los usuarios entrarían con su cuenta de Microsoft y MFA, con permisos por empresa y por país, dando solo lo necesario a cada persona. Hoy la aplicación de esta prueba no tiene inicio de sesión: es lo primero que añadiría antes de usarla en serio. En la red, la base de datos no tendría IP pública y solo la podría alcanzar la aplicación. Lo único que quedaría abierto a internet es `/avisos`, que ya se protege con la firma, y le pondría límite de tamaño y de peticiones por minuto. Si la pasarela publica sus IP, también filtraría por ellas.

La clave de la pasarela no iría en el código, ni en la imagen, ni en el archivo `.env` de producción. La guardaría en el gestor de secretos del proveedor (Key Vault en Azure) y la aplicación la leería al arrancar con una identidad propia, sin contraseñas de por medio. La cambiaría cada cierto tiempo, aceptando la clave vieja y la nueva durante unos días para no perder avisos, y dejaría registro de quién la consulta.

### 2. Respaldos

Lo importante es la base de datos: facturas, pagos y la tabla de avisos, que es la evidencia de lo que pasó con cada cobro. El código ya está en git y las imágenes se pueden reconstruir, así que no necesitan respaldo aparte. Los secretos los dejaría en el gestor con la protección contra borrado activada, no los copiaría a archivos.

Haría una copia completa cada día y guardaría además el registro de transacciones de forma continua, para poder volver a cualquier minuto y perder como mucho unos pocos. Guardaría 35 días de copias diarias y una por mes durante un año, y más si la ley de cada país lo exige; eso lo confirmaría con contabilidad. Las copias irían cifradas, una en la misma región y otra en una cuenta distinta y en otra región, con bloqueo contra borrado, para que un error o un ataque no se lleve el dato y su copia a la vez.

Para saber si un respaldo sirve, hay que restaurarlo, no basta con ver que se creó. Cada mes restauraría la última copia en una base temporal y compararía el número de filas y la suma de montos por moneda con los de la base real. Luego levantaría la aplicación sobre esa base y haría una prueba rápida: cargar los archivos de muestra y mandar un aviso. Mediría cuánto tardó todo, porque ese es el tiempo real que tendría que esperar el negocio si pasa algo. Y pondría una alerta si el respaldo o la restauración fallan.

### 3. Odoo o desarrollo propio

Haría el ERP sobre Odoo. Siete empresas en tres países, 35 usuarios, una sola persona de tecnología y cuatro meses no alcanzan para construir desde cero contabilidad, facturación, inventario, compras y permisos, y menos con la facturación electrónica de Ecuador, Colombia y Perú (SRI, DIAN y SUNAT), que es la parte más cara y la que más cambia. Odoo ya maneja varias empresas y monedas y tiene localizaciones para esos tres países. Tendría que comprobar en las primeras semanas qué trae la versión Community y qué exige Enterprise o un proveedor, porque ahí podría cambiar el presupuesto.

El módulo de logística lo dejaría funcionando tal como está y lo conectaría con Odoo, en lugar de construir el ERP encima. Un módulo hecho para un proceso puntual rara vez es una buena base para todo lo demás. Cuando Odoo ya esté estable, se decide si conviene migrarlo a un módulo de Odoo o mantenerlo aparte.

Lo que más me preocupa es que todo dependa de una sola persona: si se enferma o se va, el proyecto se detiene. Contrataría un socio implementador para el arranque y el soporte, y dejaría documentado todo. También el exceso de personalizaciones, porque cada una encarece las actualizaciones: me quedaría con los procesos estándar. La migración de clientes, productos y saldos suele costar más de lo que se espera, así que la empezaría pronto y con datos ya limpios. Y los cuatro meses son justos: pondría por escrito un alcance mínimo por empresa, saldría por fases (primero finanzas y ventas) y dejaría lo demás para después del primer cierre contable.

## 4. Parte 4: soporte técnico

### 1. Persona nueva mañana en Lima

1. Hoy mismo confirmo con Talento Humano su nombre, cargo, jefe, empresa, fecha de inicio y a qué sistemas necesita acceso, y lo dejo en un ticket.
2. Reviso que quede una licencia de Microsoft 365 libre. Si no la hay, la compro o la reasigno hoy.
3. Creo el usuario en el administrador de Microsoft 365 con el formato de correo de la empresa y la ubicación de uso en Perú (sin eso no deja asignar licencia), con una contraseña temporal que obligue a cambiarla.
4. Le asigno la licencia, espero a que se cree el buzón de Outlook y hago una prueba de enviar y recibir.
5. Lo agrego a los grupos, listas de correo, Teams y carpetas de su área, solo con lo que necesita.
6. Dejo activado el MFA con Microsoft Authenticator para que no pueda entrar sin registrarlo.
7. Preparo su portátil con el disco cifrado, antivirus, actualizaciones al día, la VPN y los programas básicos.
8. Le entrego el usuario y la contraseña por separado y no por correo: la clave se la doy a su jefe o por llamada.
9. El primer día me siento con la persona: primer inicio de sesión, registro del MFA, correo en el celular y acceso a sus sistemas. Pruebo que imprima y que no vea lo que no le corresponde.
10. Cierro el ticket con lo que se entregó y dejo anotado revisar sus accesos en un mes.

### 2. Computadora lenta en Quito que a veces no imprime

1. Pregunto qué cambió desde ayer (una actualización, un programa nuevo, un USB, algún correo raro) y si les pasa lo mismo a otras personas.
2. Paso el antivirus completo, porque una lentitud que empieza de un día para otro puede ser un virus.
3. Abro el Administrador de tareas para ver qué consume CPU, memoria y disco, y reviso que quede espacio libre en el disco.
4. Miro lo que se instaló o actualizó ayer y los programas que arrancan con Windows; si hace falta, el Visor de eventos.
5. Reviso el estado del disco (SMART). Un disco que falla vuelve lento todo y también puede trabar la impresión.
6. Pruebo la red: velocidad y ping, y que el cable o el Wi-Fi estén bien.
7. Para la impresora: veo la cola y borro lo atascado, reinicio el servicio de cola de impresión y compruebo que la impresora responda y que el controlador sea el correcto. Luego intento imprimir desde otro equipo, para saber si el problema es la computadora o la impresora.
8. Aplico lo que encontré: limpiar, desinstalar el programa problemático, actualizar el controlador o cambiar disco o memoria. Si toca reinstalar, antes saco copia de sus archivos.
9. Le pido que lo pruebe, anoto la causa y la solución en el ticket, y si vuelve a pasar lo escalo.

### 3. Contabilidad hizo clic en un enlace sospechoso y puso su contraseña

1. Lo primero, en los primeros minutos, es cambiar su contraseña y cerrar todas sus sesiones abiertas. Le pido que no apague ni borre nada del equipo.
2. Reviso sus métodos de MFA, quito los que no sean suyos y confirmo que el MFA siga activo.
3. Si el equipo pudo infectarse, lo desconecto de la red y le paso un antivirus completo.
4. Después miro si alguien ya entró: los inicios de sesión recientes (países o dispositivos raros), reglas de reenvío o de bandeja nuevas, aplicaciones a las que se dio permiso y correos enviados desde su cuenta.
5. Busco ese mismo correo en los demás buzones y lo elimino, bloqueo al remitente y el enlace, y aviso a quienes lo recibieron.
6. Aviso al responsable de finanzas para revisar pagos, cambios de cuentas bancarias y facturas de las últimas horas. Si algo parece raro, llamo al banco para detenerlo. Si usaba esa contraseña en otros sitios, también hay que cambiarla.
7. Guardo el correo original con sus encabezados, anoto la hora de cada cosa que hice, aviso a la gerencia y veo si hace falta informar a alguien por una posible fuga de datos, según la ley de cada país.
8. Cuando pase la urgencia, hablo con la persona sin regañarla, refuerzo el MFA y las reglas de acceso, y reviso por qué el filtro de correo no lo detuvo.

## 5. Parte 5: explicación del código

Los números de línea corresponden al código entregado (rama `feat/002-avisos-de-pago`). Ver el recorrido completo en la tabla de capas del [plan](https://github.com/DiegoArmand2/test-diego-guallasamin/blob/main/specs/002-avisos-de-pago/plan.md).

### 1. Conexión del backend con la base de datos

- **Librería:** `psycopg` 3 con su pool `psycopg_pool.ConnectionPool` (sin ORM; SQL parametrizado con `%s`).
- **Dónde se configura:** la URL viene de la variable de entorno `DATABASE_URL`, leída en `app/config.py:6` (`database_url()`); en Docker la arma `docker-compose.yml` (servicio `app`, variable `DATABASE_URL`) con las credenciales de `.env`. El pool se construye en `app/infrastructure/db.py:8` (`crear_pool()`: mínimo 1 y máximo 5 conexiones, creado cerrado).
- **Tablas** (`db/init.sql`, se aplica solo al crear el volumen de PostgreSQL, vía `docker-entrypoint-initdb.d`):
  - `factura` (línea 4): `factura` (PK), `empresa`, `pais`, `cliente`, `moneda`, `monto NUMERIC(18,2)`, `fecha_emision`.
  - `pago` (línea 14): `id`, `transaccion` (**UNIQUE**, `uq_pago_transaccion`), `fecha`, `referencia`, `moneda`, `monto`, `estado` (check aprobado/rechazado/reembolso), `comision`, `origen` (`csv`/`aviso`), `creado_en`; índice `ix_pago_referencia`.
  - `conciliacion` (línea 31): `id`, `creada_en`, `resultado_csv` (último `resultado.csv`).
  - `aviso` (línea 38): `id`, `recibido_en`, `cuerpo`, `firma`, `transaccion` (nulo si no se pudo leer), `resultado` (check aceptado/duplicado/rechazado), `motivo`, `asiento` (JSONB), `estado_factura`; índice `ix_aviso_transaccion`.
- **Cuándo se abre y se cierra:**
  - *El pool:* se abre al arrancar la aplicación, en `ciclo_de_vida()` (`app/api/main.py:32`, `pool.open(wait=True)` en la línea 34) y se cierra al apagarla (`pool.close()` en la línea 40).
  - *Cada conexión:* se toma del pool por operación con `with self._pool.connection() as conexion` (`app/infrastructure/repositorio.py:25,43,49,54` y `repositorio_avisos.py:89,93`) y se devuelve al salir del bloque. Ese bloque es una **transacción**: confirma (`COMMIT`) si termina bien y revierte (`ROLLBACK`) si hay una excepción.
- **Los dominios no conocen la base:** `app/domain` y `app/application` no importan `psycopg`; hablan con el puerto `SesionAvisos` (`app/application/recibir_aviso.py:40`) que implementa `SesionPostgres` (`repositorio_avisos.py:17`).

### 2. Recorrido de un aviso de pago

1. **Llega la petición:** `POST /avisos` → `recibir()` en `app/api/main.py:192`. Lee los bytes crudos con `_leer_limitado()` (línea 181; corta al superar `MAX_AVISO_BYTES`) y el encabezado `X-Firma`. No se usa un modelo Pydantic: re-serializaría el JSON y cambiaría los bytes firmados.
2. **Se delega** a `recibir_aviso()` (`app/application/recibir_aviso.py:125`) en un hilo (`run_in_threadpool`) para no bloquear el servidor mientras espera a la base.
3. **Tamaño** (línea 134): si supera el máximo → rechazado (413), guardado truncado.
4. **Firma — dónde se calcula y se compara:** `firma_valida()` en `app/domain/firma.py:11`. Calcula `HMAC-SHA256(clave, cuerpo)` en hexadecimal con `calcular_firma()` (línea 7; la clave sale de `WEBHOOK_SECRET`, `app/config.py:10`) y la compara con la recibida usando `hmac.compare_digest` sobre bytes (tiempo constante). Si no coincide (o falta, o no es hex): se guarda el aviso como `rechazado` y se responde **401**, sin abrir `pago` ni `factura` (líneas 141–145).
5. **Contenido:** `parsear_aviso()` (`app/domain/aviso.py`) valida el JSON, campos obligatorios, moneda, estado y monto (con `Decimal`). Si falla → rechazado, **422** (líneas 146–150).
6. **Transacción de base de datos:** `with abrir_sesion() as sesion` → `_procesar()` (línea 89):
   1. `pago_existe(transaccion)`: si ya hay un pago (de un aviso anterior **o del CSV**) → `_duplicado()` → **409**.
   2. `factura_bloqueada(referencia)` (`SELECT … FOR UPDATE`): si no existe o la moneda no coincide → rechazado **422** (la transacción no se consume).
   3. `insertar_pago()` con `INSERT … ON CONFLICT (transaccion) DO NOTHING RETURNING id`: si no inserta, otro aviso idéntico ganó la carrera → duplicado.
   4. Estado nuevo: `conciliar([factura], pagos_de(referencia))` (línea 101) con las reglas de la Parte 1; asiento: `generar_asiento()` (`app/domain/asiento.py`).
   5. `guardar_aviso()` con el resultado, el asiento y el estado.
7. **Se confirma** la transacción al salir del `with`: pago y aviso quedan guardados juntos o ninguno de los dos. La respuesta la arma `_respuesta_aviso()` (`main.py:162`): 200 aceptado (con asiento y estado), 409 duplicado, 401/413/422 rechazado.
8. **Después:** una nueva conciliación por archivo (`POST /conciliar`) suma a los CSV los pagos aceptados por aviso (`pagos_de_avisos`, `app/infrastructure/repositorio.py`), así ambos caminos quedan consistentes.
9. **Reinicio:** la idempotencia vive en la restricción `uq_pago_transaccion` de la base, no en memoria; por eso sobrevive a reiniciar.

### 3. Estado de una factura

- **Función:** `estado_factura(monto, cobrado, motivos)` en `app/domain/conciliacion.py:38`, llamada desde `_resultado_factura()` (línea 91) para cada factura.
- **Cálculo de `cobrado`** (`_aplicar_pago`, línea 75): suma los pagos `aprobado` de la **misma moneda**; los `reembolso` restan su valor absoluto; los `rechazado` no cuentan; un pago en otra moneda no se aplica y agrega un motivo. Las transacciones repetidas se descartan antes en `deduplicar_pagos()` (línea 21).
- **Decisión** (orden de prioridad):
  1. Si hay **algún motivo** (moneda distinta, factura repetida, monto de factura inválido, reembolsos mayores a lo cobrado, transacción repetida con datos distintos) → **Observada** (los motivos se muestran).
  2. `cobrado > monto` → **Pago en exceso**.
  3. `cobrado == monto` → **Pagada**.
  4. `0 < cobrado < monto` → **Pago parcial**.
  5. En otro caso (`cobrado == 0`) → **Pendiente**.
- El saldo es `max(0, monto − cobrado)`. Los montos son `Decimal`, no `float`, para que la comparación de igualdad sea exacta.
- La misma función se usa en la conciliación por archivo y en los avisos, por lo que ambos caminos dan el mismo estado.

### 4. Uso de IA

- **Herramienta:** Claude Code (modelo Sonnet 5.5) en el editor. Se usó para: estructura Spec Kit (spec → plan → tareas → implementación), el dominio y la API de las Partes 1 y 2, las pruebas, el Docker Compose y el borrador de las respuestas de las Partes 3 y 4.
- **Qué se corrigió o cambió de lo generado:**
  - **Aviso 3 del enunciado:** se comprobó con HMAC que su firma corresponde a `monto 760000` (el cuerpo trae `76000`); se decidió que debe ser **rechazado**.
  - **«No registrar nada»:** se resolvió la contradicción del enunciado (punto 1 frente al punto 4): sin efecto de negocio, pero el rechazo queda como auditoría; se corrigieron tres reglas del repositorio que decían lo contrario.
  - **Pruebas:** dos errores de las propias pruebas generadas (número de línea esperado y un override de dependencias en otra instancia de FastAPI) se corrigieron en la prueba, no en el código.
  - **Base:** se quitó un `CHECK (monto > 0)` de `factura` porque el dominio debe poder representar una factura con monto inválido y marcarla *Observada*.
  - **Entorno:** los puertos 8000 y 55432 estaban ocupados en la máquina de desarrollo; se hizo configurable `APP_PORT` y no se publica el puerto de la base.
  - **Revisión:** se ejecutaron las pruebas (113 definidas: 107 sin base y 6 de integración con la base real, incluida concurrencia) y se verificó con `curl` en Docker; lo que no se verificó está en «Pendiente conocido» del README.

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
