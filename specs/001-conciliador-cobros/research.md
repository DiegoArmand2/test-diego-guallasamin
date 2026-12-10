# Research: Conciliador de cobros

| Decisión | Elección | Alternativas descartadas |
|---|---|---|
| Lenguaje/framework | Python 3.12 + FastAPI | Node/Express: sin ventaja; Odoo: demasiado pesado para 3 h |
| Driver | psycopg 3 con consultas parametrizadas | SQLAlchemy: capa extra que explicar en la Parte 5 |
| Base | PostgreSQL 16 en Compose | SQLite: válida, pero `UNIQUE` y concurrencia del webhook se demuestran mejor con Postgres |
| Dinero | `decimal.Decimal`, `NUMERIC(18,2)` | `float`: errores de redondeo |
| CSV | módulo `csv` estándar, `utf-8-sig`, `strip` en cabeceras | pandas: dependencia pesada, esconde la validación fila a fila |
| Cruce | diccionarios por referencia normalizada (O(n)) | joins anidados O(n²) |
| Esquema | `db/init.sql` montado en `docker-entrypoint-initdb.d` | migraciones con Alembic: excesivo para el alcance |
| Subida | `multipart/form-data` con `python-multipart` | JSON con CSV embebido: menos natural |

Sin `NEEDS CLARIFICATION` pendientes.
