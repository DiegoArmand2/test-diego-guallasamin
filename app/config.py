"""Configuración leída de variables de entorno (nunca valores fijos en el código)."""

import os


def database_url() -> str:
    return os.environ["DATABASE_URL"]


def webhook_secret() -> str:
    """Clave HMAC de la pasarela (Parte 2). Solo por entorno."""
    return os.environ["WEBHOOK_SECRET"]


# Cuentas del asiento: configurables; estos nombres son solo el valor por defecto de desarrollo.
CUENTA_DEBE_POR_DEFECTO = "Bancos / pasarela"
CUENTA_HABER_POR_DEFECTO = "Cuentas por cobrar clientes"
MAX_AVISO_BYTES_POR_DEFECTO = 64 * 1024


def cuenta_debe() -> str:
    return os.environ.get("CUENTA_DEBE", CUENTA_DEBE_POR_DEFECTO)


def cuenta_haber() -> str:
    return os.environ.get("CUENTA_HABER", CUENTA_HABER_POR_DEFECTO)


def max_aviso_bytes() -> int:
    return int(os.environ.get("MAX_AVISO_BYTES", MAX_AVISO_BYTES_POR_DEFECTO))


SAMPLES_DIR_POR_DEFECTO = "samples"


def samples_dir() -> str:
    """Carpeta con los CSV de muestra del enunciado (botón «usar archivos de muestra»)."""
    return os.environ.get("SAMPLES_DIR", SAMPLES_DIR_POR_DEFECTO)
