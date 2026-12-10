# Código limpio (siempre aplicable)

- **Reutilizar antes de crear:** buscar la función o consulta que ya lo hace. Dos copias de la misma lógica se unifican.
- No dejar código muerto, comentado ni parámetros «por si acaso».
- Límites para código nuevo: complejidad ciclomática ≤ 10; archivos ≤ 500 líneas; funciones de una pantalla. Si no cabe, se divide por responsabilidad.
- Nombres del dominio en español (`factura`, `pago`, `referencia`), como en el enunciado; comentarios que explican el porqué.
- Sin `# noqa` ni `type: ignore` sin una razón escrita al lado.
- Linter y formateador del lenguaje elegido (p. ej. `ruff`) sin errores antes de cerrar un tramo.
