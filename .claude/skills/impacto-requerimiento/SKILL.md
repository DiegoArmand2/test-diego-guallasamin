---
name: impacto-requerimiento
description: "Analiza el impacto de un cambio o requisito sobre lo ya construido antes de implementar (reglas, datos, riesgos, supuestos abiertos). No implementa código."
argument-hint: "Cambio o requisito a evaluar"
---

## User Input

```text
$ARGUMENTS
```

Va **antes** de `/speckit-specify`. No implementa código ni crea specs.

1. Leer el pedido y contrastarlo con `docs/enunciado.md`, `.claude/rules/reglas-de-negocio-conciliacion.md`, `specs/` y `docs/decisiones/`.
2. Alertas: *funcionalidad existente* (qué hay hoy y qué cambia), *partes afectadas* (conciliador, webhook, base, README), *severidad* Baja/Media/Alta.
3. Salida: resumen · qué cambia · partes afectadas · reglas implicadas · esfuerzo (S/M/L, en minutos dado el límite de 3 h) y riesgos · supuestos abiertos como preguntas sí/no · propuesta de alcance.
4. Pedir confirmación de alcance. **No arrancar Spec Kit hasta que el usuario confirme.**
