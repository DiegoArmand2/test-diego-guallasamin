# Constitution — Conciliador de pagos Sudcorp (prueba técnica)

Versión 1.0 · 2026-12-10. Prueba técnica de 3 horas (jueves 10/12/2026, 17:00–20:00 hora de Ecuador).
El enunciado vive en `docs/enunciado.md`. Modificar un principio exige dejarlo escrito en `docs/decisiones/`.

## Principios (no negociables)

1. **El enunciado manda.** Alcance, reglas de negocio y entregables salen de `docs/enunciado.md`. Lo ambiguo se
   decide con el criterio más prudente y se **documenta en el README** (supuestos); no se inventan reglas.
2. **Funcionando a medias y explicado, antes que completo sin funcionar.** Orden: Parte 1 → 2 → 3 → 4 → 5.
   Cada parte queda ejecutable antes de empezar la siguiente.
3. **Se prueba con datos distintos a los del enunciado.** Nada de montos, referencias ni monedas quemadas;
   los datos sucios (espacios, mayúsculas/minúsculas, duplicados, monedas cruzadas, referencias inexistentes) se normalizan o se señalan.
4. **Dinero con `Decimal`, nunca `float`.** Moneda por factura; nunca se suman monedas distintas.
5. **Idempotencia en la base.** Una transacción se cuenta una sola vez: restricción única en la base (`UNIQUE`),
   no solo una comprobación en memoria; sobrevive a reinicios.
6. **Seguridad del webhook.** HMAC-SHA256 sobre el **cuerpo crudo** (bytes) con comparación en tiempo constante
   (`hmac.compare_digest`); firma inválida → rechazar y **no registrar nada** de negocio. La clave viene de variable
   de entorno, nunca del código ni del repo.
7. **Backend + base de datos reales.** Servidor HTTP que persiste en la base (PostgreSQL vía Docker Compose),
   levantable con un solo comando y revisable sin herramientas pagadas.
8. **Entrega que se explica sola.** README con ejecución en < 10 min, partes completadas/pendientes, IA usada,
   respuestas de las Partes 3–5 y el resultado de los tres avisos. Cada afirmación coincide con el código (archivo y función).
9. **Reglas de negocio en el dominio**, puras y probadas; los endpoints y el acceso a datos solo coordinan.

## Flujo de trabajo

- Spec Kit para lo que se construye (specify → plan → tasks → implement), en versión ligera dado el tiempo.
- Nunca commit directo en `main`: rama → commit → push. PR solo si se pide.
- Calidad mínima: pruebas de las reglas de negocio y del webhook en verde antes de entregar.
