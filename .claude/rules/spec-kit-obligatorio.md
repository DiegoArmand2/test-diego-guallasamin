# Spec Kit obligatorio (siempre aplicable)

Todo código nuevo de la solución sigue el ciclo, en versión ligera (la prueba dura 3 horas):

```text
1. /speckit-specify   2. /speckit-clarify (solo si hay ambigüedad real)   3. /speckit-plan
4. /speckit-tasks     5. /speckit-analyze (opcional)                       6. /speckit-implement
7. /tests             8. /verify                                           9. preguntar: ¿versionar (guardar cambios)?
```

- Una spec por parte del enunciado (Parte 1, 2…), en `specs/NNN-<tema>/`. No hace falta una spec para el README ni para las Partes 3–5 (texto).
- ❌ Codear sin spec/plan/tasks. ❌ Cerrar sin preguntar si versionar.
- Nunca commit en `main`; no sugerir PR salvo que se pida. Cierre de tramo: resumen, feature y cómo probar (comando exacto).
