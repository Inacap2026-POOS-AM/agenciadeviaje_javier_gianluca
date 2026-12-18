"""Validación y saneamiento de datos de entrada (RNF: seguridad)."""
import re
import unicodedata
from datetime import date, datetime

from errores import ValidacionError

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def texto(valor, campo, minimo=1, maximo=100):
    """Limpia un texto, rechaza caracteres de control y valida largo."""
    if not isinstance(valor, str):
        raise ValidacionError(f"{campo} debe ser texto.")
    valor = unicodedata.normalize("NFC", valor).strip()
    if any(unicodedata.category(c).startswith("C") for c in valor):
        raise ValidacionError(f"{campo} contiene caracteres no permitidos.")
    if not (minimo <= len(valor) <= maximo):
        raise ValidacionError(
            f"{campo} debe tener entre {minimo} y {maximo} caracteres.")
    return valor


def email(valor):
    valor = texto(valor, "Email", 5, 120).lower()
    if not _EMAIL_RE.match(valor):
        raise ValidacionError("El email no tiene un formato válido.")
    return valor


def password(valor):
    """Política: 8-64 caracteres, mayúscula, minúscula, dígito y símbolo."""
    if not isinstance(valor, str) or not (8 <= len(valor) <= 64):
        raise ValidacionError("La contraseña debe tener entre 8 y 64 caracteres.")
    reglas = [
        (r"[a-z]", "una minúscula"),
        (r"[A-Z]", "una mayúscula"),
        (r"\d", "un dígito"),
        (r"[^A-Za-z0-9]", "un símbolo"),
    ]
    faltan = [d for patron, d in reglas if not re.search(patron, valor)]
    if faltan:
        raise ValidacionError("La contraseña debe incluir " + ", ".join(faltan) + ".")
    return valor


def entero(valor, campo, minimo=0, maximo=10**9):
    try:
        n = int(str(valor).strip())
    except (ValueError, TypeError):
        raise ValidacionError(f"{campo} debe ser un número entero.")
    if not (minimo <= n <= maximo):
        raise ValidacionError(f"{campo} debe estar entre {minimo} y {maximo}.")
    return n


def fecha(valor, campo):
    """Acepta AAAA-MM-DD y devuelve un objeto date."""
    if isinstance(valor, date):
        return valor
    try:
        return datetime.strptime(str(valor).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidacionError(f"{campo} debe tener formato AAAA-MM-DD.")
