"""Hashing de contraseñas con bcrypt (librería oficial de PyPI)."""
import bcrypt

_COSTO = 12  # factor de trabajo de bcrypt


def hashear(password: str) -> str:
    # bcrypt solo procesa 72 bytes; la política limita a 64 caracteres.
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(_COSTO)).decode("ascii")


def verificar(password: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("ascii"))
    except ValueError:
        return False


# Hash ficticio: se verifica contra él cuando el email no existe, para que
# el tiempo de respuesta no revele si la cuenta está registrada.
HASH_FICTICIO = hashear("Contraseña-Ficticia-1!")
