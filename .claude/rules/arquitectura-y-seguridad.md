# Arquitectura y seguridad (siempre aplicable)

- Capas: `api` (HTTP) → `application` (casos de uso) → `domain` (reglas puras) ← `infrastructure` (base de datos, archivos).
  El dominio no importa el framework web ni el driver de la base. Reglas de negocio nunca en rutas ni en SQL.
- Dinero: `Decimal` con la precisión de la moneda; comparar con `Decimal`, no con `float`. Moneda en cada importe.
- Firma del webhook: HMAC-SHA256 hex sobre el **cuerpo crudo**, comparada con `hmac.compare_digest`. No re-serializar el JSON
  antes de firmar. Firma inválida → 401, sin efecto de negocio (solo registro de auditoría del aviso rechazado).
- Idempotencia: `UNIQUE(transaccion)` en la base; el duplicado se detecta por la restricción (o `INSERT … ON CONFLICT`), no solo por un `SELECT` previo.
- Entradas: normalizar referencias (`strip`, mayúsculas), monedas (mayúsculas) y montos (`Decimal`); validar tipos y rechazar con mensaje claro.
- Sin secretos en el repo: clave HMAC y credenciales de la base por variables de entorno (`.env.example` con valores de ejemplo, `.env` en `.gitignore`).
- Esquema: se crea con un script SQL/migración versionado y reproducible al levantar Docker; no a mano.
- Conexión: una por petición o pool; siempre cerrada (context manager). Consultas parametrizadas, nunca por concatenación.
