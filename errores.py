"""Excepciones propias del sistema Viajes Aventura."""


class ViajesError(Exception):
    """Clase base de todos los errores controlados del sistema."""


class ValidacionError(ViajesError):
    """Dato ingresado inválido (formato, rango, longitud)."""


class AutenticacionError(ViajesError):
    """Credenciales inválidas o cuenta bloqueada."""


class AutorizacionError(ViajesError):
    """El usuario no tiene permisos para la operación."""


class NoEncontradoError(ViajesError):
    """El registro solicitado no existe."""


class ReglaNegocioError(ViajesError):
    """Se viola una regla del negocio (cupos, dependencias, etc.)."""
