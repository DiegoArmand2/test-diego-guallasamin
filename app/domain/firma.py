"""Firma de los avisos: HMAC-SHA256 en hexadecimal sobre los bytes exactos del cuerpo."""

import hashlib
import hmac


def calcular_firma(secreto: bytes, cuerpo: bytes) -> str:
    return hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()


def firma_valida(secreto: bytes, cuerpo: bytes, firma_recibida: str | None) -> bool:
    """Compara en tiempo constante (compare_digest) y sobre bytes: tolera firmas vacías,
    truncadas, no hexadecimales o con caracteres no ASCII sin lanzar excepciones."""
    if not firma_recibida:
        return False
    esperada = calcular_firma(secreto, cuerpo).encode("ascii")
    recibida = firma_recibida.strip().lower().encode("utf-8")
    return hmac.compare_digest(esperada, recibida)
