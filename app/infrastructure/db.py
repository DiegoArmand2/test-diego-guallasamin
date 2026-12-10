"""Conexión a PostgreSQL con psycopg 3: un pool que se abre al arrancar y se cierra al apagar."""

from psycopg_pool import ConnectionPool

from app.config import database_url


def crear_pool() -> ConnectionPool:
    """Se crea cerrado; la API lo abre en el arranque (lifespan) y lo cierra al apagar."""
    return ConnectionPool(database_url(), min_size=1, max_size=5, open=False)
