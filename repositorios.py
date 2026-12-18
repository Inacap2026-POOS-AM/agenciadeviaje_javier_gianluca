"""Repositorios (DAO). Todas las consultas son parametrizadas (anti SQL injection)."""
import sqlite3
from typing import List, Optional

from db import Database
from errores import NoEncontradoError, ReglaNegocioError
from modelos import Destino, Paquete, Reserva, Usuario


class UsuarioRepo:
    def __init__(self, db: Database):
        self.db = db

    def contar(self) -> int:
        with self.db.transaccion() as con:
            return con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]

    def crear(self, u: Usuario, password_hash: str) -> Usuario:
        try:
            with self.db.transaccion() as con:
                cur = con.execute(
                    "INSERT INTO usuarios (nombre, email, password_hash, rol) VALUES (?,?,?,?)",
                    (u.nombre, u.email, password_hash, u.rol))
                u.id = cur.lastrowid
        except sqlite3.IntegrityError:
            raise ReglaNegocioError("Ya existe una cuenta con ese email.")
        return u

    def obtener_credenciales(self, email: str):
        """Devuelve la fila completa (incluye hash y contadores) o None."""
        with self.db.transaccion() as con:
            return con.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()

    def registrar_fallo(self, usuario_id: int, intentos: int, bloqueado_hasta: Optional[str]):
        with self.db.transaccion() as con:
            con.execute("UPDATE usuarios SET intentos_fallidos=?, bloqueado_hasta=? WHERE id=?",
                        (intentos, bloqueado_hasta, usuario_id))

    def reiniciar_intentos(self, usuario_id: int):
        self.registrar_fallo(usuario_id, 0, None)


class DestinoRepo:
    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _a_destino(f) -> Destino:
        return Destino(f["nombre"], f["pais"], f["descripcion"], f["costo_base"], f["id"])

    def crear(self, d: Destino) -> Destino:
        try:
            with self.db.transaccion() as con:
                cur = con.execute(
                    "INSERT INTO destinos (nombre, pais, descripcion, costo_base) VALUES (?,?,?,?)",
                    (d.nombre, d.pais, d.descripcion, d.costo_base))
                d.id = cur.lastrowid
        except sqlite3.IntegrityError:
            raise ReglaNegocioError("Ya existe un destino con ese nombre.")
        return d

    def obtener(self, destino_id: int) -> Destino:
        with self.db.transaccion() as con:
            f = con.execute("SELECT * FROM destinos WHERE id=?", (destino_id,)).fetchone()
        if f is None:
            raise NoEncontradoError(f"No existe el destino {destino_id}.")
        return self._a_destino(f)

    def listar(self) -> List[Destino]:
        with self.db.transaccion() as con:
            filas = con.execute("SELECT * FROM destinos ORDER BY nombre").fetchall()
        return [self._a_destino(f) for f in filas]

    def actualizar(self, d: Destino):
        try:
            with self.db.transaccion() as con:
                cur = con.execute(
                    "UPDATE destinos SET nombre=?, pais=?, descripcion=?, costo_base=? WHERE id=?",
                    (d.nombre, d.pais, d.descripcion, d.costo_base, d.id))
                if cur.rowcount == 0:
                    raise NoEncontradoError(f"No existe el destino {d.id}.")
        except sqlite3.IntegrityError:
            raise ReglaNegocioError("Ya existe un destino con ese nombre.")

    def eliminar(self, destino_id: int):
        try:
            with self.db.transaccion() as con:
                cur = con.execute("DELETE FROM destinos WHERE id=?", (destino_id,))
                if cur.rowcount == 0:
                    raise NoEncontradoError(f"No existe el destino {destino_id}.")
        except sqlite3.IntegrityError:
            raise ReglaNegocioError(
                "No se puede eliminar: el destino forma parte de uno o más paquetes.")


class PaqueteRepo:
    def __init__(self, db: Database):
        self.db = db

    def _cargar(self, con, fila) -> Paquete:
        dests = con.execute(
            """SELECT d.* FROM destinos d
               JOIN paquete_destinos pd ON pd.destino_id = d.id
               WHERE pd.paquete_id = ? ORDER BY d.nombre""", (fila["id"],)).fetchall()
        return Paquete(fila["nombre"], fila["fecha_inicio"], fila["fecha_fin"],
                       fila["cupos_totales"], fila["cupos_disponibles"],
                       [DestinoRepo._a_destino(d) for d in dests], fila["id"])

    def crear(self, p: Paquete) -> Paquete:
        with self.db.transaccion() as con:
            cur = con.execute(
                """INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos_totales, cupos_disponibles)
                   VALUES (?,?,?,?,?)""",
                (p.nombre, p.fecha_inicio.isoformat(), p.fecha_fin.isoformat(),
                 p.cupos_totales, p.cupos_disponibles))
            p.id = cur.lastrowid
            con.executemany("INSERT INTO paquete_destinos (paquete_id, destino_id) VALUES (?,?)",
                            [(p.id, d.id) for d in p.destinos])
        return p

    def obtener(self, paquete_id: int) -> Paquete:
        with self.db.transaccion() as con:
            f = con.execute("SELECT * FROM paquetes WHERE id=?", (paquete_id,)).fetchone()
            if f is None:
                raise NoEncontradoError(f"No existe el paquete {paquete_id}.")
            return self._cargar(con, f)

    def listar(self) -> List[Paquete]:
        with self.db.transaccion() as con:
            filas = con.execute("SELECT * FROM paquetes ORDER BY fecha_inicio").fetchall()
            return [self._cargar(con, f) for f in filas]

    def eliminar(self, paquete_id: int):
        try:
            with self.db.transaccion() as con:
                cur = con.execute("DELETE FROM paquetes WHERE id=?", (paquete_id,))
                if cur.rowcount == 0:
                    raise NoEncontradoError(f"No existe el paquete {paquete_id}.")
        except sqlite3.IntegrityError:
            raise ReglaNegocioError("No se puede eliminar: el paquete tiene reservas.")


class ReservaRepo:
    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _a_reserva(f) -> Reserva:
        return Reserva(f["usuario_id"], f["paquete_id"], f["personas"], f["total"],
                       f["estado"], f["fecha_reserva"], f["paquete_nombre"], f["id"])

    _SELECT = """SELECT r.*, p.nombre AS paquete_nombre FROM reservas r
                 JOIN paquetes p ON p.id = r.paquete_id"""

    def crear_con_descuento_de_cupos(self, r: Reserva) -> Reserva:
        """Descuenta cupos e inserta la reserva en UNA transacción atómica."""
        with self.db.transaccion() as con:
            cur = con.execute(
                """UPDATE paquetes SET cupos_disponibles = cupos_disponibles - ?
                   WHERE id = ? AND cupos_disponibles >= ?""",
                (r.personas, r.paquete_id, r.personas))
            if cur.rowcount == 0:
                raise ReglaNegocioError("No hay cupos suficientes en el paquete.")
            cur = con.execute(
                "INSERT INTO reservas (usuario_id, paquete_id, personas, total) VALUES (?,?,?,?)",
                (r.usuario_id, r.paquete_id, r.personas, r.total))
            r.id = cur.lastrowid
        return r

    def historial(self, usuario_id: int) -> List[Reserva]:
        with self.db.transaccion() as con:
            filas = con.execute(self._SELECT + " WHERE r.usuario_id=? ORDER BY r.id DESC",
                                (usuario_id,)).fetchall()
        return [self._a_reserva(f) for f in filas]

    def todas(self) -> List[Reserva]:
        with self.db.transaccion() as con:
            filas = con.execute(self._SELECT + " ORDER BY r.id DESC").fetchall()
        return [self._a_reserva(f) for f in filas]

    def obtener(self, reserva_id: int) -> Reserva:
        with self.db.transaccion() as con:
            f = con.execute(self._SELECT + " WHERE r.id=?", (reserva_id,)).fetchone()
        if f is None:
            raise NoEncontradoError(f"No existe la reserva {reserva_id}.")
        return self._a_reserva(f)

    def cancelar_y_liberar_cupos(self, r: Reserva):
        with self.db.transaccion() as con:
            cur = con.execute("UPDATE reservas SET estado='cancelada' WHERE id=? AND estado='confirmada'",
                              (r.id,))
            if cur.rowcount == 0:
                raise ReglaNegocioError("La reserva ya estaba cancelada.")
            con.execute("UPDATE paquetes SET cupos_disponibles = cupos_disponibles + ? WHERE id=?",
                        (r.personas, r.paquete_id))
