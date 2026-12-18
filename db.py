"""Capa de persistencia: conexión SQLite y esquema."""
import os
import sqlite3
from contextlib import contextmanager

RUTA_POR_DEFECTO = os.environ.get("VIAJES_DB", "viajes_aventura.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'cliente' CHECK (rol IN ('cliente','admin')),
    intentos_fallidos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta TEXT
);
CREATE TABLE IF NOT EXISTS destinos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    pais TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    costo_base INTEGER NOT NULL CHECK (costo_base > 0)
);
CREATE TABLE IF NOT EXISTS paquetes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT NOT NULL,
    cupos_totales INTEGER NOT NULL CHECK (cupos_totales > 0),
    cupos_disponibles INTEGER NOT NULL CHECK (cupos_disponibles >= 0)
);
CREATE TABLE IF NOT EXISTS paquete_destinos (
    paquete_id INTEGER NOT NULL REFERENCES paquetes(id) ON DELETE CASCADE,
    destino_id INTEGER NOT NULL REFERENCES destinos(id) ON DELETE RESTRICT,
    PRIMARY KEY (paquete_id, destino_id)
);
CREATE TABLE IF NOT EXISTS reservas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    paquete_id INTEGER NOT NULL REFERENCES paquetes(id) ON DELETE RESTRICT,
    personas INTEGER NOT NULL CHECK (personas > 0),
    total INTEGER NOT NULL CHECK (total >= 0),
    estado TEXT NOT NULL DEFAULT 'confirmada' CHECK (estado IN ('confirmada','cancelada')),
    fecha_reserva TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
"""


class Database:
    """Encapsula la conexión. Cada operación usa una transacción atómica."""

    def __init__(self, ruta: str = RUTA_POR_DEFECTO):
        self.ruta = ruta
        with self.transaccion() as con:
            con.executescript(ESQUEMA)

    @contextmanager
    def transaccion(self):
        con = sqlite3.connect(self.ruta)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
