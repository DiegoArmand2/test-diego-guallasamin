# Prueba técnica – Analista Senior de Desarrollo y Mantenimiento de Sistemas

Horario: jueves 10/12/2026, 17:00–20:00 (hora de Ecuador). Correos después de las 20:00 no se evalúan. 3 horas. Datos ficticios.
IA permitida (Claude, ChatGPT, Copilot…): se evalúa que funcione y que se entienda y explique cada parte. La entrega se explica sola.
Se probará la herramienta con **otros** archivos de pagos y facturas. Tecnología libre, con backend + base de datos
(SQLite, PostgreSQL, MySQL o la de Odoo), revisable sin herramientas pagadas.

## Entregables (un solo correo)
1. Repositorio público o .zip con todo el código. 2. Dockerfile o docker-compose.yml (app + base). 3. README: ejecutar en < 10 min,
partes completadas, pendientes, IA usada. 4. `resultado.csv` generado por la aplicación (Parte 1). 5. Respuestas Partes 3, 4 y 5.
6. Opcional: enlace a la app publicada.
Tiempo sugerido: P1 60 min · P2 50 · P3 25 · P4 20 · P5 25. Mejor partes funcionando a medias y bien explicadas que todo sin funcionar.

## Parte 1: conciliador de cobros
Leer `facturas.csv` y `pagos.csv` (subidos o leídos), cruzar cada pago con su factura por `referencia`, asignar estado a cada factura
(Pagada, Pago parcial, Pendiente, Pago en exceso u Observada —con motivo—), listar pagos sin factura, mostrar por moneda
(total cobrado, total de comisiones, saldo pendiente por cobrar) y exportar `resultado.csv`.
Reglas: solo cuentan pagos `aprobado`; `reembolso` resta lo cobrado de esa factura; `rechazado` no cuenta; un pago solo se aplica a
factura de la misma moneda (si no, factura Observada y el pago no se aplica); una transacción no se cuenta dos veces; revisar los datos
antes de cruzar (pueden tener errores de archivo real).
Datos de ejemplo: `samples/facturas.csv` y `samples/pagos.csv`.

## Parte 2: avisos de pago (webhook) y base de datos
Endpoint HTTP POST con el JSON en el cuerpo y la firma en el encabezado `X-Firma`. Firma = HMAC-SHA256 hex sobre el contenido exacto
con la clave `sudcorp-prueba-2026`. Por aviso: (1) comprobar firma; si no coincide, rechazar y no registrar nada; (2) no procesar dos veces
la misma transacción (responder duplicado); (3) si es válido, nuevo y `aprobado`: mostrar el asiento contable (cuenta, debe, haber) y el nuevo
estado de la factura; (4) guardar en la base cada aviso y su resultado (aceptado, duplicado, rechazado); el duplicado se detecta aunque la app se reinicie.
Avisos de prueba en orden: ver `samples/avisos.md`. El README incluye qué respondió la solución a cada uno y con qué se enviaron (curl/Postman).

## Parte 3: infraestructura y arquitectura
Contenedor: Dockerfile o docker-compose.yml que levanta app y base con un solo comando (escrito en el README). Responder (máx. media página c/u):
1. **Despliegue para el grupo** (uso desde Ecuador, Colombia y Perú): dónde alojar, cómo proteger el acceso (HTTPS, usuarios, red) y dónde guardar la clave de la pasarela.
2. **Respaldos:** qué, cada cuánto, dónde y cómo comprobar que un respaldo sirve para restaurar.
3. **Odoo o desarrollo propio:** 7 empresas, 3 países, ~35 personas, 1 persona de tecnología, ERP en ~4 meses, ya existe un módulo de logística interno. ¿Sobre Odoo, desde cero o sobre ese módulo? Por qué y riesgos.

## Parte 4: soporte técnico (pasos breves y numerados)
1. Entra mañana una persona nueva en Lima: correo Outlook, licencia Office 365 y acceso seguro desde el primer día.
2. Usuario en Quito: computadora muy lenta desde ayer y a veces no imprime: diagnóstico y orden de revisión.
3. Contabilidad hizo clic en un enlace sospechoso y escribió su contraseña: qué hacer en la primera hora.

## Parte 5: explica tu código (archivo y función/líneas reales; lo genérico resta puntos)
1. Conexión backend–base: librería, dónde se configura, tablas y campos, cuándo se abre y se cierra la conexión.
2. Recorrido de un aviso: desde la petición hasta guardado/rechazado, incluido dónde se calcula y compara la firma.
3. Estado de una factura: cómo decide Pagada, Pago parcial, Pendiente, Pago en exceso u Observada.
4. Uso de IA: herramientas, para qué partes y qué se corrigió o cambió de lo entregado.
