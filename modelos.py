"""Clases de dominio (modelo UML). Cada clase valida su propio estado."""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

import validaciones as v

MARGEN_AGENCIA = 0.10  # 10 % de recargo de gestión sobre la suma de destinos


@dataclass
class Usuario:
    nombre: str
    email: str
    rol: str = "cliente"            # "cliente" | "admin"
    id: Optional[int] = None

    def __post_init__(self):
        self.nombre = v.texto(self.nombre, "Nombre", 2, 80)
        self.email = v.email(self.email)
        if self.rol not in ("cliente", "admin"):
            raise v.ValidacionError("Rol inválido.")

    @property
    def es_admin(self) -> bool:
        return self.rol == "admin"


@dataclass
class Destino:
    nombre: str
    pais: str
    descripcion: str
    costo_base: int                 # CLP por persona
    id: Optional[int] = None

    def __post_init__(self):
        self.nombre = v.texto(self.nombre, "Nombre del destino", 2, 80)
        self.pais = v.texto(self.pais, "País", 2, 60)
        self.descripcion = v.texto(self.descripcion, "Descripción", 0, 300)
        self.costo_base = v.entero(self.costo_base, "Costo base", 1, 100_000_000)


@dataclass
class Paquete:
    nombre: str
    fecha_inicio: date
    fecha_fin: date
    cupos_totales: int
    cupos_disponibles: int
    destinos: List[Destino] = field(default_factory=list)
    id: Optional[int] = None

    def __post_init__(self):
        self.nombre = v.texto(self.nombre, "Nombre del paquete", 3, 80)
        self.fecha_inicio = v.fecha(self.fecha_inicio, "Fecha de inicio")
        self.fecha_fin = v.fecha(self.fecha_fin, "Fecha de término")
        if self.fecha_fin < self.fecha_inicio:
            raise v.ValidacionError("La fecha de término no puede ser anterior al inicio.")
        self.cupos_totales = v.entero(self.cupos_totales, "Cupos", 1, 10_000)

    def costo_por_persona(self) -> int:
        """Suma de destinos + margen de la agencia (RF-08)."""
        base = sum(d.costo_base for d in self.destinos)
        return round(base * (1 + MARGEN_AGENCIA))

    def hay_disponibilidad(self, personas: int = 1) -> bool:
        return self.cupos_disponibles >= personas and self.fecha_inicio >= date.today()


@dataclass
class Reserva:
    usuario_id: int
    paquete_id: int
    personas: int
    total: int
    estado: str = "confirmada"      # "confirmada" | "cancelada"
    fecha_reserva: str = ""
    paquete_nombre: str = ""
    id: Optional[int] = None
