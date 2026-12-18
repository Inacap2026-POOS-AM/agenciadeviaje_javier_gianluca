"""Viajes Aventura - interfaz de consola.  Ejecutar:  python main.py"""
import getpass
import sys

from db import Database
from errores import ViajesError
from servicios import (AuthServicio, DestinoServicio, PaqueteServicio,
                       ReservaServicio)


def clp(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


def pedir(msg: str) -> str:
    return input(msg).strip()


def pedir_password(msg="Contraseña: ") -> str:
    return getpass.getpass(msg)     # no se muestra en pantalla


class App:
    def __init__(self):
        db = Database()
        self.auth = AuthServicio(db)
        self.destinos = DestinoServicio(db)
        self.paquetes = PaqueteServicio(db)
        self.reservas = ReservaServicio(db)
        self.usuario = None

    # ---------- utilidades de impresión ----------
    def _ver_destinos(self):
        lista = self.destinos.listar()
        if not lista:
            print("  (sin destinos registrados)")
        for d in lista:
            print(f"  [{d.id}] {d.nombre} - {d.pais} | {clp(d.costo_base)} p/p | {d.descripcion}")
        return lista

    def _ver_paquetes(self, lista):
        if not lista:
            print("  (sin paquetes)")
        for p in lista:
            nombres = ", ".join(d.nombre for d in p.destinos)
            print(f"  [{p.id}] {p.nombre} | {p.fecha_inicio} a {p.fecha_fin} | "
                  f"cupos {p.cupos_disponibles}/{p.cupos_totales} | "
                  f"{clp(p.costo_por_persona())} p/p | Destinos: {nombres}")

    def _ver_reservas(self, lista):
        if not lista:
            print("  (sin reservas)")
        for r in lista:
            print(f"  [{r.id}] {r.paquete_nombre} | {r.personas} pers. | "
                  f"{clp(r.total)} | {r.estado} | {r.fecha_reserva} (usuario {r.usuario_id})")

    # ---------- flujo principal ----------
    def ejecutar(self):
        print("=== VIAJES AVENTURA ===")
        if self.auth.no_hay_usuarios():
            print("Primera ejecución: cree la cuenta del administrador.")
            while self.auth.no_hay_usuarios():
                self._guardar(self._registrar, rol="admin")
        while True:
            if self.usuario is None:
                if not self._menu_inicio():
                    return
            elif self.usuario.es_admin:
                self._menu_admin()
            else:
                self._menu_cliente()

    def _menu_inicio(self) -> bool:
        print("\n1) Iniciar sesión\n2) Registrarse\n0) Salir")
        op = pedir("> ")
        if op == "1":
            self._guardar(self._login)
        elif op == "2":
            self._guardar(self._registrar)
        elif op == "0":
            return False
        return True

    def _guardar(self, fn, *a, **k):
        """Ejecuta una acción mostrando errores controlados sin trazas internas."""
        try:
            fn(*a, **k)
        except ViajesError as e:
            print(f"✗ {e}")
        except ValueError:
            print("✗ Ingrese un número válido.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperación cancelada.")

    def _registrar(self, rol="cliente"):
        nombre = pedir("Nombre: ")
        email = pedir("Email: ")
        pw = pedir_password()
        if pw != pedir_password("Repita la contraseña: "):
            print("✗ Las contraseñas no coinciden.")
            return
        self.auth.registrar(nombre, email, pw, rol)
        print("✓ Cuenta creada. Ya puede iniciar sesión.")

    def _login(self):
        email = pedir("Email: ")
        self.usuario = self.auth.login(email, pedir_password())
        print(f"✓ Bienvenido/a, {self.usuario.nombre} ({self.usuario.rol}).")

    # ---------- menú cliente ----------
    def _menu_cliente(self):
        print("\n--- Menú cliente ---\n1) Ver paquetes disponibles\n2) Reservar"
              "\n3) Mi historial\n4) Cancelar reserva\n0) Cerrar sesión")
        op = pedir("> ")
        if op == "1":
            self._guardar(lambda: self._ver_paquetes(self.paquetes.disponibles()))
        elif op == "2":
            self._guardar(self._reservar)
        elif op == "3":
            self._guardar(lambda: self._ver_reservas(self.reservas.historial(self.usuario)))
        elif op == "4":
            self._guardar(lambda: print("✓ Reserva cancelada:",
                          self.reservas.cancelar(self.usuario, pedir("ID de reserva: ")).id))
        elif op == "0":
            self.usuario = None

    def _reservar(self):
        self._ver_paquetes(self.paquetes.disponibles())
        pid = int(pedir("ID del paquete: ") or 0)
        n = pedir("Cantidad de personas: ")
        r = self.reservas.reservar(self.usuario, pid, n)
        print(f"✓ Reserva #{r.id} confirmada. Total: {clp(r.total)}")

    # ---------- menú admin ----------
    def _menu_admin(self):
        print("\n--- Menú administrador ---\n1) Listar destinos\n2) Crear destino"
              "\n3) Modificar destino\n4) Eliminar destino\n5) Crear paquete"
              "\n6) Listar paquetes\n7) Calcular costo de una selección"
              "\n8) Ver todas las reservas\n0) Cerrar sesión")
        op = pedir("> ")
        acciones = {"1": self._ver_destinos, "2": self._crear_destino,
                    "3": self._modificar_destino, "4": self._eliminar_destino,
                    "5": self._crear_paquete,
                    "6": lambda: self._ver_paquetes(self.paquetes.listar()),
                    "7": self._calcular, "8": lambda: self._ver_reservas(self.reservas.todas(self.usuario))}
        if op in acciones:
            self._guardar(acciones[op])
        elif op == "0":
            self.usuario = None

    def _crear_destino(self):
        d = self.destinos.crear(self.usuario, pedir("Nombre: "), pedir("País: "),
                                pedir("Descripción: "), pedir("Costo base por persona (CLP): "))
        print(f"✓ Destino creado con ID {d.id}.")

    def _modificar_destino(self):
        self._ver_destinos()
        did = int(pedir("ID a modificar: ") or 0)
        self.destinos.modificar(self.usuario, did, pedir("Nuevo nombre: "), pedir("Nuevo país: "),
                                pedir("Nueva descripción: "), pedir("Nuevo costo base: "))
        print("✓ Destino actualizado.")

    def _eliminar_destino(self):
        self._ver_destinos()
        did = int(pedir("ID a eliminar: ") or 0)
        if pedir("¿Confirma? (s/N): ").lower() == "s":
            self.destinos.eliminar(self.usuario, did)
            print("✓ Destino eliminado.")

    def _ids(self, texto):
        try:
            return [int(x) for x in texto.replace(" ", "").split(",") if x]
        except ValueError:
            print("✗ Ingrese IDs numéricos separados por coma.")
            return []

    def _crear_paquete(self):
        self._ver_destinos()
        ids = self._ids(pedir("IDs de destinos (ej: 1,3): "))
        print("  Costo estimado por persona:", clp(self.paquetes.calcular_costo(ids)))
        p = self.paquetes.crear(self.usuario, pedir("Nombre del paquete: "),
                                pedir("Fecha inicio (AAAA-MM-DD): "), pedir("Fecha fin (AAAA-MM-DD): "),
                                pedir("Cupos: "), ids)
        print(f"✓ Paquete creado con ID {p.id}.")

    def _calcular(self):
        self._ver_destinos()
        ids = self._ids(pedir("IDs de destinos (ej: 1,3): "))
        print("  Costo por persona:", clp(self.paquetes.calcular_costo(ids)))


if __name__ == "__main__":
    try:
        App().ejecutar()
    except (KeyboardInterrupt, EOFError):
        print("\nHasta pronto.")
        sys.exit(0)
