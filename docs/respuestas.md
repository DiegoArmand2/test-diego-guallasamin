# Respuestas: Partes 3 y 4

Contenedor (Parte 3): `docker compose up --build` levanta la aplicación y PostgreSQL (ver [README](../README.md)).

# Parte 3: infraestructura y arquitectura

## 1. Despliegue para el grupo

**Dónde.** En una nube con región en Sudamérica (p. ej. Azure Brasil Sur o AWS São Paulo): la latencia desde Quito, Bogotá y Lima es similar y baja (~60–100 ms), y no se opera un datacenter con una sola persona de tecnología. Como el grupo ya usa Microsoft 365, Azure encaja: la misma identidad (Entra ID) sirve a usuarios y aplicación. La app corre como contenedores (Container Apps o una VM con Docker Compose al inicio) y la base como PostgreSQL administrado (parches y respaldos incluidos).

**Acceso.**
- **HTTPS siempre:** TLS en un balanceador/WAF (Front Door o Caddy/Nginx con certificados automáticos), HTTP redirigido, HSTS.
- **Usuarios:** inicio de sesión con Entra ID (OIDC) con MFA, roles por empresa y país (mínimo privilegio). *Hoy la app de la prueba no tiene autenticación de usuarios: es lo primero que se agregaría.*
- **Red:** la base sin IP pública, solo accesible desde la subred de la app; la app con solo el 443 abierto. El único endpoint público para terceros es `POST /avisos`, protegido por la firma HMAC, límite de tamaño y de tasa (y lista de IP de la pasarela si las publica); el resto, solo con sesión o VPN.
- Registros de acceso y alertas por intentos de firma inválida.

**Clave secreta de la pasarela.** En un gestor de secretos (Azure Key Vault / AWS Secrets Manager), nunca en el repositorio, la imagen ni el `.env` de producción. La app la recibe al arrancar como variable de entorno inyectada con una identidad administrada (sin contraseñas para obtenerla). Se rota periódicamente aceptando dos claves a la vez durante el cambio; acceso y lecturas auditadas. En desarrollo se usa `.env` (fuera de git) con una clave ficticia.

## 2. Respaldos

**Qué.** (1) La base PostgreSQL —facturas, pagos y la tabla `aviso`, que es la evidencia de auditoría—; (2) la configuración (variables no secretas, `docker-compose`, esquema SQL), que ya vive en git; (3) los secretos, con el gestor activando eliminación suave y copia, sin volcarlos a archivos. Las imágenes están en el registro de contenedores y se reconstruyen desde git.

**Cada cuánto.** Archivado continuo del registro de transacciones (recuperación a un punto en el tiempo, pérdida máxima ≈ 5 min) más una copia completa diaria. Retención: 35 días diarios, 12 meses mensuales, y los años que exija la normativa contable de cada país (a confirmar con contabilidad).

**Dónde.** Regla 3-2-1: la copia del proveedor en la misma región, otra copia cifrada en otra región y en otra cuenta/suscripción, con bloqueo contra borrado (inmutable) para resistir un error humano o un ransomware.

**Cómo saber que sirve.** Un respaldo que no se restauró no existe:
1. Cada mes, un proceso automático restaura la copia más reciente en una base temporal.
2. Comprueba conteos de filas y sumas de control contra el origen (p. ej. `count(*)` de `pago` y `aviso`, suma de montos por moneda).
3. Arranca la aplicación contra esa base y ejecuta una prueba de humo (cargar la muestra y enviar un aviso).
4. Mide el tiempo real de restauración (objetivo: menos de 2 horas) y lo compara con lo prometido.
5. Alerta si falla un respaldo o la restauración; una vez al año, simulacro completo de recuperación ante desastre con la persona de reemplazo.

## 3. Odoo o desarrollo propio

**Decisión: ERP sobre Odoo**, con el módulo de logística existente integrado, no como base.

**Por qué.**
- **Plazo y capacidad:** 7 empresas, 3 países, 35 usuarios, una persona de tecnología y 4 meses. Construir un ERP desde cero (contabilidad, facturación, inventario, compras, permisos, reportes) no cabe en ese plazo ni con ese equipo.
- **Lo difícil ya existe:** Odoo trae multiempresa y multimoneda, y localizaciones contables para Ecuador, Colombia y Perú (plan de cuentas, impuestos y facturación electrónica ante SRI, DIAN y SUNAT). La facturación electrónica por país es el mayor costo oculto de un desarrollo propio.
- **El módulo de logística:** no es una base adecuada para un ERP (cubre un solo proceso y su diseño responde a una necesidad puntual). Se mantiene en operación al inicio y se integra con Odoo por API; se migra a un módulo de Odoo después, si su calidad lo justifica.

**Riesgos y cómo mitigarlos.**
- **Cobertura de la localización:** algunas funciones de facturación electrónica pueden requerir la edición Enterprise o un proveedor; se valida en las dos primeras semanas con casos reales de cada país.
- **Una sola persona de tecnología** (punto único de falla): contratar un socio implementador/soporte, documentar y capacitar a un segundo responsable.
- **Sobrepersonalización:** limitar el alcance a procesos estándar; cada personalización encarece las actualizaciones.
- **Migración de datos y adopción:** limpiar maestros (clientes, productos, saldos) y capacitar por área; salida por fases (finanzas y ventas primero, luego compras e inventario) y por país, en paralelo con el sistema anterior un ciclo contable.
- **Cumplimiento y 4 meses:** el plazo es ajustado; se acuerda un mínimo viable por empresa y se rechaza el crecimiento de alcance hasta después del primer cierre contable.

# Parte 4: soporte técnico

## 1. Persona nueva mañana en Lima (correo, Office 365, acceso seguro)

1. **Hoy:** confirmar con Talento Humano nombre, cargo, jefe, empresa/país, fecha de inicio y qué accesos necesita; abrir un ticket con esos datos.
2. Verificar que hay una **licencia de Microsoft 365** libre (si no, comprarla o reasignarla hoy).
3. Crear el usuario en Microsoft 365 / Entra ID con el formato de correo corporativo, **ubicación de uso = Perú** (sin ella no se asigna la licencia) y contraseña temporal con cambio obligatorio.
4. Asignar la **licencia**; esperar a que se cree el buzón de Outlook y comprobar que recibe y envía.
5. Agregarlo a grupos y listas de su área, Teams y carpetas compartidas según su cargo (mínimo privilegio).
6. **Seguridad:** exigir MFA (Microsoft Authenticator) desde el primer inicio de sesión mediante acceso condicional; sin MFA no entra.
7. **Equipo:** preparar el portátil inscrito en Intune, con disco cifrado (BitLocker), antivirus (Defender), actualizaciones, VPN y aplicaciones estándar.
8. Entregar las credenciales por un canal distinto al correo (a su jefe o por llamada), nunca por escrito en el mismo mensaje que el usuario.
9. **Primer día:** acompañarlo en el primer inicio de sesión, registro de MFA, correo en el móvil y acceso a los sistemas; probar que imprime y que accede a lo que debe (y a nada más).
10. Cerrar el ticket documentando lo entregado y la fecha para revisar sus accesos en 30 días.

## 2. Equipo lento en Quito desde ayer y a veces no imprime

1. **Delimitar:** preguntar qué cambió ayer (actualizaciones, programas nuevos, USB, correos extraños) y si afecta a otros; ver si la lentitud es constante o por momentos.
2. **Seguridad primero** (porque «desde ayer» puede ser malware): análisis completo con el antivirus y revisar procesos o extensiones desconocidos.
3. **Recursos:** Administrador de tareas: CPU, memoria, disco y red; qué proceso consume. Espacio libre en disco (> 15 %).
4. **Qué cambió:** historial de actualizaciones, programas instalados ayer y de inicio; Visor de eventos y Monitor de confiabilidad.
5. **Salud del disco:** estado SMART; un disco que falla causa lentitud y también cuelga la impresión.
6. **Red:** probar velocidad y ping (un cable o Wi-Fi malo también ralentiza).
7. **Impresión:** ver la cola y vaciar trabajos atascados; reiniciar el servicio de cola de impresión; comprobar que la impresora responde (ping/IP) y el controlador; probar imprimir desde otro equipo para saber si falla el PC o la impresora.
8. Aplicar la corrección (limpiar, desinstalar, actualizar controlador, reemplazar disco o memoria) y **respaldar sus archivos antes de reinstalar**.
9. Pedirle que lo pruebe, documentar la causa y la solución en el ticket; si reaparece, escalar.

## 3. Contabilidad hizo clic en un enlace sospechoso y escribió su contraseña (primera hora)

1. **Minutos 0–10, contener:** pedir a la persona que no apague el equipo ni borre nada; **restablecer su contraseña ya** y **revocar todas las sesiones** y tokens activos.
2. Revisar sus métodos de MFA y quitar los que no sean suyos; confirmar que MFA siga activo.
3. Si el equipo pudo infectarse, **aislarlo de la red** (Defender / desconectar el cable) y lanzar análisis completo.
4. **Minutos 10–30, ver si ya entraron:** inicios de sesión recientes (lugares, IP, dispositivos extraños), **reglas de reenvío o de bandeja** nuevas, permisos de aplicaciones concedidos y correos enviados desde su cuenta.
5. **Minutos 30–45, frenar la propagación:** buscar el mismo correo en todos los buzones y eliminarlo; bloquear el remitente, el dominio y el enlace; avisar a quienes ya lo recibieron.
6. **Daño en contabilidad:** avisar al responsable financiero; revisar pagos, cambios de datos bancarios y facturas de las últimas horas y, si hay algo sospechoso, llamar al banco para detenerlo. Cambiar la contraseña en otros sitios donde la reutilizara.
7. **Minutos 45–60, registrar y comunicar:** guardar el correo original con sus encabezados y la hora de cada acción; informar a la jefatura y evaluar si hay que notificar por posible exposición de datos (según las normas de cada país).
8. **Después:** capacitar a la persona (sin culpa), reforzar MFA y acceso condicional, y revisar si el filtro de correo debió detenerlo.
