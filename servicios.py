"""Capa de servicios: reglas de negocio, autenticación y autorización."""
from datetime import date, datetime, timedelta
from typing import List

import seguridad
import validaciones as v
from db import Database
from errores import (AutenticacionError, AutorizacionError, NoEncontradoError,
                     ReglaNegocioError)
from modelos import MARGEN_AGENCIA, Destino, Paquete, Reserva, Usuario
from repositorios import DestinoRepo, PaqueteRepo, ReservaRepo, UsuarioRepo

MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 5
MAX_PERSONAS_POR_RESERVA = 10


def exigir_admin(usuario: Usuario):
    if usuario is None or not usuario.es_admin:
        raise AutorizacionError("Operación permitida solo para administradores.")


class AuthServicio:
    def __init__(self, db: Database):
        self.repo = UsuarioRepo(db)

    def no_hay_usuarios(self) -> bool:
        return self.repo.contar() == 0

    def registrar(self, nombre, email, password, rol="cliente") -> Usuario:
        usuario = Usuario(nombre, email, rol)          # valida nombre/email/rol
        v.password(password)                           # valida política
        return self.repo.crear(usuario, seguridad.hashear(password))

    def login(self, email, password) -> Usuario:
        try:
            email = v.email(email)
        except Exception:
            raise AutenticacionError("Credenciales inválidas.")
        fila = self.repo.obtener_credenciales(email)
        if fila is None:
            seguridad.verificar(password, seguridad.HASH_FICTICIO)  # igualar tiempos
            raise AutenticacionError("Credenciales inválidas.")

        if fila["bloqueado_hasta"]:
            if datetime.fromisoformat(fila["bloqueado_hasta"]) > datetime.now():
                raise AutenticacionError(
                    f"Cuenta bloqueada temporalmente. Intente en {MINUTOS_BLOQUEO} minutos.")

        if not seguridad.verificar(password, fila["password_hash"]):
            intentos = fila["intentos_fallidos"] + 1
            hasta = None
            if intentos >= MAX_INTENTOS:
                hasta = (datetime.now() + timedelta(minutes=MINUTOS_BLOQUEO)).isoformat()
                intentos = 0
            self.repo.registrar_fallo(fila["id"], intentos, hasta)
            raise AutenticacionError("Credenciales inválidas.")

        self.repo.reiniciar_intentos(fila["id"])
        return Usuario(fila["nombre"], fila["email"], fila["rol"], fila["id"])


class DestinoServicio:
    def __init__(self, db: Database):
        self.repo = DestinoRepo(db)

    def crear(self, actor, nombre, pais, descripcion, costo_base) -> Destino:
        exigir_admin(actor)
        return self.repo.crear(Destino(nombre, pais, descripcion, costo_base))

    def modificar(self, actor, destino_id, nombre, pais, descripcion, costo_base) -> Destino:
        exigir_admin(actor)
        d = Destino(nombre, pais, descripcion, costo_base, destino_id)
        self.repo.actualizar(d)
        return d

    def eliminar(self, actor, destino_id):
        exigir_admin(actor)
        self.repo.eliminar(destino_id)

    def listar(self) -> List[Destino]:
        return self.repo.listar()

    def obtener(self, destino_id) -> Destino:
        return self.repo.obtener(destino_id)


class PaqueteServicio:
    def __init__(self, db: Database):
        self.repo = PaqueteRepo(db)
        self.destinos = DestinoRepo(db)

    def calcular_costo(self, destino_ids: List[int]) -> int:
        """Costo por persona para una selección de destinos (RF-08)."""
        base = sum(self.destinos.obtener(i).costo_base for i in set(destino_ids))
        return round(base * (1 + MARGEN_AGENCIA))

    def crear(self, actor, nombre, inicio, fin, cupos, destino_ids: List[int]) -> Paquete:
        exigir_admin(actor)
        if not destino_ids:
            raise ReglaNegocioError("El paquete debe incluir al menos un destino.")
        dests = [self.destinos.obtener(i) for i in dict.fromkeys(destino_ids)]
        p = Paquete(nombre, inicio, fin, cupos, v.entero(cupos, "Cupos", 1, 10_000), dests)
        if p.fecha_inicio < date.today():
            raise ReglaNegocioError("La fecha de inicio no puede estar en el pasado.")
        return self.repo.crear(p)

    def eliminar(self, actor, paquete_id):
        exigir_admin(actor)
        self.repo.eliminar(paquete_id)

    def listar(self) -> List[Paquete]:
        return self.repo.listar()

    def disponibles(self) -> List[Paquete]:
        return [p for p in self.repo.listar() if p.hay_disponibilidad()]

    def obtener(self, paquete_id) -> Paquete:
        return self.repo.obtener(paquete_id)


class ReservaServicio:
    def __init__(self, db: Database):
        self.repo = ReservaRepo(db)
        self.paquetes = PaqueteRepo(db)

    def reservar(self, usuario: Usuario, paquete_id, personas) -> Reserva:
        personas = v.entero(personas, "Cantidad de personas", 1, MAX_PERSONAS_POR_RESERVA)
        paquete = self.paquetes.obtener(paquete_id)
        if paquete.fecha_inicio < date.today():
            raise ReglaNegocioError("El paquete ya inició; no admite reservas.")
        total = paquete.costo_por_persona() * personas   # el precio lo calcula el servidor
        reserva = Reserva(usuario.id, paquete.id, personas, total)
        return self.repo.crear_con_descuento_de_cupos(reserva)

    def historial(self, usuario: Usuario) -> List[Reserva]:
        return self.repo.historial(usuario.id)

    def todas(self, actor: Usuario) -> List[Reserva]:
        exigir_admin(actor)
        return self.repo.todas()

    def cancelar(self, usuario: Usuario, reserva_id) -> Reserva:
        r = self.repo.obtener(v.entero(reserva_id, "ID de reserva", 1))
        # Un cliente solo puede cancelar SUS reservas (control de acceso por objeto).
        if r.usuario_id != usuario.id and not usuario.es_admin:
            raise NoEncontradoError(f"No existe la reserva {reserva_id}.")
        self.repo.cancelar_y_liberar_cupos(r)
        r.estado = "cancelada"
        return r
