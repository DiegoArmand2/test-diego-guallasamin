# CLAUDE.md — conciliador-pagos-sudcorp (prueba técnica)

Conciliador de cobros + webhook firmado + base de datos para el grupo Sudcorp. Prueba de 3 horas (10/12/2026, 17:00–20:00 Ecuador).
Lee primero `.specify/memory/constitution.md` y `docs/enunciado.md`.

- **El enunciado manda** (`docs/enunciado.md`). Lo ambiguo se decide con prudencia y se anota como supuesto en el README; no se inventan reglas.
- Trabajo nuevo = Spec Kit ligero (specify → plan → tasks → implement), una spec por parte. Orden: Parte 1 → 2 → 3 → 4 → 5.
- Nunca commit directo en `main`; rama → commit → push. No sugerir PR salvo que se pida.
- Dinero con `Decimal`; unicidad de transacción garantizada en la base; HMAC sobre el cuerpo crudo con `hmac.compare_digest`.
- Sin secretos en el repo (`WEBHOOK_SECRET` y credenciales por variables de entorno; `.env.example` sí se versiona).
- Se probará con **otros archivos**: nada de datos del enunciado en el código (solo en `samples/` y `tests/`).
- Antes de cerrar un tramo: linter + pruebas + `docker compose up --build` desde cero + `curl` real.
- Desconocido → `docs/decisiones/*.md`.

## Gobierno del repo (reglas y skills)

Reglas siempre aplicables, léelas al empezar:
[`spec-kit-obligatorio`](.claude/rules/spec-kit-obligatorio.md),
[`reglas-de-negocio-conciliacion`](.claude/rules/reglas-de-negocio-conciliacion.md),
[`entregables-prueba-tecnica`](.claude/rules/entregables-prueba-tecnica.md),
[`arquitectura-y-seguridad`](.claude/rules/arquitectura-y-seguridad.md),
[`sin-valores-quemados`](.claude/rules/sin-valores-quemados.md),
[`rendimiento`](.claude/rules/rendimiento.md),
[`codigo-limpio`](.claude/rules/codigo-limpio.md),
[`solid-y-responsabilidades`](.claude/rules/solid-y-responsabilidades.md),
[`refactorizacion`](.claude/rules/refactorizacion.md),
[`entrega-y-verificacion-real`](.claude/rules/entrega-y-verificacion-real.md),
[`secretos-y-acceso-al-servidor`](.claude/rules/secretos-y-acceso-al-servidor.md),
[`mejora-continua-del-gobierno`](.claude/rules/mejora-continua-del-gobierno.md).
Al tocar el área: [`base-de-datos`](.claude/rules/base-de-datos.md) (nombres, índices, esquema).

Skills en `.claude/skills/`: `impacto-requerimiento`, `speckit-{specify,clarify,plan,tasks,analyze,implement,converge,checklist,constitution,taskstoissues}`,
`tests`, `verify`. Orden: impacto → specify → clarify → plan → tasks → analyze → implement → tests → verify → preguntar «¿versionar (guardar cambios)?».
Plantillas y scripts de Spec Kit en `.specify/`.

## Memoria del proyecto

Léala al empezar y **agregue ahí lo que aprenda** (sin secretos): @.claude/memoria/MEMORIA.md
