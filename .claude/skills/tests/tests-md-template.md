# Plantilla `tests.md`

Crear en `specs/<feature>/tests.md`.

```markdown
# Tests — <feature>

- **Feature**: specs/<feature>
- **Updated**: YYYY-MM-DD

## Matriz AC → TC

| AC | Historia | Capa | Prueba | Archivo | Esperado | Estado | TC |
|----|----------|------|--------|---------|----------|--------|-----|
| US1-AC1 | US1 | unit\|api\|bd\|front | … | `backend/tests/unit/test_x.py::test_y` | … | PASS\|FAIL\|GAP | TC-EVA-001 |

## Gaps

| AC | Motivo (sin inventar datos) |
|----|-----------------------------|
| USn-ACm | … |

## Cómo correr

    scripts/verificar.sh -r backend/tests/unit/test_x.py frontend/tests/x.test.tsx

Tras actualizar la matriz, cerrar con `/verify`.
```
