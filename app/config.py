"""Configuración leída de variables de entorno (nunca valores fijos en el código)."""

import os


def database_url() -> str:
    return os.environ["DATABASE_URL"]


def webhook_secret() -> str:
    """Clave HMAC de la pasarela (Parte 2). Solo por entorno."""
    return os.environ["WEBHOOK_SECRET"]
