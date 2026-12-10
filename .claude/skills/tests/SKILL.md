---
name: tests
description: "Genera/actualiza tests.md desde los Acceptance Scenarios de spec.md, escribe las pruebas derivables y reporta cobertura AC→TC. Nunca inventa casos."
argument-hint: "Feature opcional (ej. specs/001-conciliador); por defecto la feature activa"
compatibility: "Requiere .specify/ y specs/<feature>/spec.md"
---

## User Input

```text
$ARGUMENTS
```

## Límites

No inventar casos de negocio ni datos que la spec no diga (constitución §1). Si un Acceptance Scenario no alcanza para una prueba → **GAP** en `tests.md`. **Nunca edita `spec.md`**: si un AC es ambiguo → `/speckit-clarify` o `docs/decisiones/`.

## Pruebas del proyecto

| Qué | Dónde | Notas |
|---|---|---|
| Reglas de dominio (estado de factura, normalización, duplicados, monedas) | `tests/unit/` | puras, sin base |
| Firma HMAC y webhook | `tests/api/` | con los 3 avisos del enunciado y firma alterada |
| Persistencia e idempotencia tras reinicio | `tests/integration/` | base real/desechable |
| Conciliación extremo a extremo | `tests/` + `samples/` | con los CSV del enunciado **y** con CSV distintos (referencias en minúscula, moneda cruzada, exceso, sin factura) |

Usar el framework del lenguaje elegido (p. ej. `pytest`); no introducir otra herramienta salvo que lo diga `plan.md`.
Probar los valores esperados a mano antes de fijarlos (redondeo, signo del reembolso).

## Identificadores

AC: `US{n}-AC{m}`. TC: `TC-<PREFIX>-NNN` (p. ej. `CON`, `WEB`). Citar en el test: `# cubre US1-AC2 · TC-CON-003`.

## Outline

1. Resolver feature (`$ARGUMENTS` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`); sin `spec.md` → detenerse.
2. Extraer ACs (Given/When/Then). 3. Buscar pruebas existentes que ya los cubran. 4. Escribir las que falten o marcar GAP.
5. Escribir `specs/<feature>/tests.md` con `tests-md-template.md` (en esta carpeta). 6. Correr solo esas pruebas y registrar PASS/FAIL real (si falta la base: `ENVIRONMENT`, no fingir PASS).

Reporte final: cobertura X/Y ACs, TCs nuevos, resultado y siguiente paso (`/verify`).
