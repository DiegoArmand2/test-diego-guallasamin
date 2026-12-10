---
name: verify
description: "Gate de calidad del conciliador: linter, pruebas, trazabilidad AC→TC, verificación real con Docker y curl, y veredicto QUALITY GATE PASS/FAIL."
argument-hint: "Feature opcional (ej. specs/001-conciliador); por defecto la feature activa"
compatibility: "Requiere specs/<feature>/tests.md generado por /tests"
---

## User Input

```text
$ARGUMENTS
```

## Regla dura

Si una prueba falla porque el código no representa el negocio, **no** parchear el código solo para ponerla en verde ni editar la spec para silenciarla. Clasificar la causa; si es de negocio → `/speckit-clarify` o `docs/decisiones/`.

## Outline

1. Resolver feature como `/tests`; exigir `tests.md`.
2. Correr linter y la suite completa (comando definido en `plan.md`, p. ej. `ruff check . && pytest`).
3. Actualizar la columna Estado de `tests.md`; trazabilidad `FR → AC → TC → PASS/FAIL`.
4. Clasificar fallas: `TEST` · `CODE` · `DATA` · `ENVIRONMENT` · `SPECIFICATION`.
5. **Verificación real** (regla `entrega-y-verificacion-real`): `docker compose down -v && docker compose up --build`, enviar los 3 avisos con `curl`, regenerar `resultado.csv` y probar con CSV distintos. Declarar lo que **no** se pudo ver.
6. Revisión sobre el diff (reglas `sin-valores-quemados`, `rendimiento`, `codigo-limpio`): literales de negocio, consultas en ciclos, `float` para dinero, secretos, duplicación.
7. Contrastar con la regla `entregables-prueba-tecnica` (README, resultado.csv, Parte 5 con archivo/función reales).

## Reporte final

```text
QUALITY GATE: PASS | FAIL
Cobertura: X/Y ACs con prueba (Z gaps)
Linter ok | Pruebas N pasan
Docker desde cero: ok | falla
Avisos 1/2/3: <respuesta real de cada uno>
Pendiente (no bloquea): ...
```

Cerrar preguntando exactamente: **¿versionar (guardar cambios)?** (sin sugerir PR).
