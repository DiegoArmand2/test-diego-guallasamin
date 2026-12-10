# Base de datos (aplicable al tocar el esquema o las consultas)

- Nombres en snake_case, tablas en singular, clave primaria `id`, claves foráneas `<entidad>_id`.
- Restricciones con nombre: `pk_`, `fk_<tabla>_<ref>`, `uq_<tabla>_<campo>`, `ck_<tabla>_<regla>`, `ix_<tabla>_<columnas>`.
  Lo que el dominio da por único (transacción, factura) se garantiza **también en la base**.
- Importes en `NUMERIC(18,2)` (o la precisión de la moneda), nunca `FLOAT`. Fechas como `DATE`/`TIMESTAMPTZ`.
- Índice en toda columna por la que se filtra o une (`referencia`, `factura`, `transaccion`).
- Ninguna consulta dentro de un ciclo: traer por lotes (`IN`, `JOIN`).
- Cada aviso recibido se guarda con su resultado (`aceptado` | `duplicado` | `rechazado`), incluidos los de firma inválida, que solo quedan como auditoría y nunca crean pagos ni consumen la transacción.
- El esquema inicial se aplica solo al levantar el contenedor (`init.sql` o migración al arrancar); cambios posteriores, nueva migración, nunca editar una aplicada.
