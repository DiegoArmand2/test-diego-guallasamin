# Rendimiento (siempre aplicable)

- **Ninguna consulta dentro de un ciclo:** los datos de varias filas se traen en una consulta (`JOIN`, `IN`).
- Conciliar en memoria con diccionarios indexados por referencia (O(n)), no con búsquedas anidadas O(n²).
- Los archivos de pagos/facturas se leen en una pasada; pensar en miles de filas, no solo en los 13 pagos del ejemplo.
- Índices en columnas por las que se filtra o une (`referencia`, `transaccion`).
