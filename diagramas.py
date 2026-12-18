"""Genera los diagramas UML, BPMN y ER con Graphviz (se usan en el informe)."""
import os

from graphviz import Digraph

CARPETA = "diagramas"
FUENTE = "Helvetica"


def _base(nombre, **graph):
    g = Digraph(nombre, format="png")
    g.attr("graph", dpi="170", fontname=FUENTE, **graph)
    g.attr("node", fontname=FUENTE, fontsize="11")
    g.attr("edge", fontname=FUENTE, fontsize="10")
    return g


def _guardar(g):
    os.makedirs(CARPETA, exist_ok=True)
    g.render(os.path.join(CARPETA, g.name), cleanup=True)
    return os.path.join(CARPETA, g.name + ".png")


# ------------------------------------------------------------------ UML
def casos_de_uso():
    g = _base("uml_casos_de_uso", rankdir="LR", nodesep="0.35", ranksep="1.2")
    g.attr("node", shape="box", style="rounded,filled", fillcolor="#E8F0FE")
    g.node("cli", "«actor»\nCliente", shape="box", fillcolor="#FFF2CC", style="filled")
    g.node("adm", "«actor»\nAdministrador", shape="box", fillcolor="#FFF2CC", style="filled")
    with g.subgraph(name="cluster_sis") as s:
        s.attr(label="Sistema Viajes Aventura", style="rounded", color="#555555")
        s.attr("node", shape="ellipse", style="filled", fillcolor="#E8F0FE")
        casos = {
            "cu1": "CU-01 Registrarse", "cu2": "CU-02 Iniciar sesión",
            "cu3": "CU-03 Consultar paquetes\ndisponibles", "cu4": "CU-04 Reservar paquete",
            "cu5": "CU-05 Consultar historial\nde reservas", "cu6": "CU-06 Cancelar reserva",
            "cu7": "CU-07 Gestionar destinos\n(crear/modificar/eliminar/listar)",
            "cu8": "CU-08 Crear paquete turístico", "cu9": "CU-09 Calcular costo\nde selección",
            "cu10": "CU-10 Ver todas las reservas",
        }
        for k, t in casos.items():
            s.node(k, t)
    for cu in ("cu1", "cu2", "cu3", "cu4", "cu5", "cu6"):
        g.edge("cli", cu, dir="none")
    for cu in ("cu2", "cu7", "cu8", "cu9", "cu10"):
        g.edge("adm", cu, dir="none")
    g.edge("cu4", "cu2", style="dashed", label="«include»", arrowhead="vee", constraint="false")
    g.edge("cu8", "cu9", style="dashed", label="«include»", arrowhead="vee", constraint="false")
    return _guardar(g)


def _clase(nombre, atributos, metodos, color="#E8F0FE", id=None, lr=False):
    a = "".join(x + "\\l" for x in atributos)
    m = "".join(x + "\\l" for x in metodos)
    return dict(name=id or nombre, label=(nombre + "|" + a + "|" + m) if lr else ("{" + nombre + "|" + a + "|" + m + "}"),
                shape="record", style="filled", fillcolor=color)


def clases_dominio():
    g = _base("uml_clases_dominio", rankdir="LR", nodesep="0.6", ranksep="1.2")
    for c in (
        _clase("Usuario", ["- id: int", "- nombre: str", "- email: str", "- rol: str"],
               ["+ es_admin(): bool"], lr=True),
        _clase("Destino", ["- id: int", "- nombre: str", "- pais: str",
                           "- descripcion: str", "- costo_base: int"], [], lr=True),
        _clase("Paquete", ["- id: int", "- nombre: str", "- fecha_inicio: date",
                           "- fecha_fin: date", "- cupos_totales: int",
                           "- cupos_disponibles: int", "- destinos: List[Destino]"],
               ["+ costo_por_persona(): int", "+ hay_disponibilidad(personas): bool"], lr=True),
        _clase("Reserva", ["- id: int", "- usuario_id: int", "- paquete_id: int",
                           "- personas: int", "- total: int", "- estado: str",
                           "- fecha_reserva: str"], [], lr=True),
    ):
        g.node(**c)
    g.edge("Paquete", "Destino", dir="both", arrowtail="odiamond", arrowhead="none",
           taillabel="*", headlabel="1..*", label="  incluye")
    g.edge("Usuario", "Reserva", arrowhead="none", taillabel="1", headlabel="*", label="  realiza")
    g.edge("Reserva", "Paquete", arrowhead="none", taillabel="*", headlabel="1", label="  de")
    return _guardar(g)


def clases_capas():
    g = _base("uml_clases_servicios", rankdir="TB", nodesep="0.3", ranksep="0.7")
    g.node(**_clase("App (main.py)", ["- usuario: Usuario"],
                    ["+ ejecutar()", "- _menu_admin()", "- _menu_cliente()"], "#FFF2CC", id="main"))
    servs = [
        ("AuthServicio", ["+ registrar()", "+ login()"], "UsuarioRepo"),
        ("DestinoServicio", ["+ crear()", "+ modificar()", "+ eliminar()", "+ listar()"], "DestinoRepo"),
        ("PaqueteServicio", ["+ crear()", "+ calcular_costo()", "+ disponibles()"], "PaqueteRepo"),
        ("ReservaServicio", ["+ reservar()", "+ historial()", "+ cancelar()"], "ReservaRepo"),
    ]
    for s, ms, repo in servs:
        g.node(**_clase(s, [], ms))
        g.node(**_clase(repo, [], ["+ crear()", "+ obtener()", "+ listar()"], "#E2F0D9"))
        g.edge("main", s)
        g.edge(s, repo)
        g.edge(repo, "Database")
    g.node(**_clase("Database", ["- ruta: str"], ["+ transaccion()"], "#F8CBAD"))
    g.node(**_clase("seguridad", [], ["+ hashear()", "+ verificar()"], "#F8CBAD", id="Seg"))
    g.edge("AuthServicio", "Seg", style="dashed", arrowhead="vee")
    return _guardar(g)


# ------------------------------------------------------------------ BPMN
def _bpmn_nodos(g):
    g.attr("node", shape="box", style="rounded,filled", fillcolor="#FFFFFF")


def bpmn_reserva():
    g = _base("bpmn_reserva", rankdir="LR", nodesep="0.35", ranksep="0.45", compound="true")
    with g.subgraph(name="cluster_cli") as c:
        c.attr(label="Cliente", style="filled", color="#999999", fillcolor="#F4F8FF")
        c.attr("node", shape="box", style="rounded,filled", fillcolor="#FFFFFF")
        c.node("ini", "", shape="circle", width="0.3", style="filled", fillcolor="#C6E0B4")
        c.node("t1", "Iniciar sesión")
        c.node("t2", "Consultar paquetes\ndisponibles")
        c.node("t3", "Elegir paquete e\ningresar n° de personas")
        c.node("t9", "Recibir confirmación\ny total a pagar")
        c.node("fin_ok", "", shape="doublecircle", width="0.3", style="filled", fillcolor="#F4B183")
        c.node("t_err", "Corregir datos")
    with g.subgraph(name="cluster_sis") as s:
        s.attr(label="Sistema Viajes Aventura", style="filled", color="#999999", fillcolor="#FFFBF0")
        s.attr("node", shape="box", style="rounded,filled", fillcolor="#FFFFFF")
        s.node("t4", "Validar datos\ny sesión")
        s.node("g1", "¿Datos\nválidos?", shape="diamond", style="filled", fillcolor="#FFE699")
        s.node("t5", "Verificar fecha\ny cupos")
        s.node("g2", "¿Hay cupos\nsuficientes?", shape="diamond", style="filled", fillcolor="#FFE699")
        s.node("t6", "Calcular total\n(servidor)")
        s.node("t7", "Descontar cupos y guardar\nreserva (1 transacción)")
        s.node("t8", "Informar falta\nde disponibilidad")
        s.node("fin_no", "", shape="doublecircle", width="0.3", style="filled", fillcolor="#F4B183")
    g.edge("ini", "t1"); g.edge("t1", "t2"); g.edge("t2", "t3"); g.edge("t3", "t4")
    g.edge("t4", "g1"); g.edge("g1", "t5", label="Sí")
    g.edge("g1", "t_err", label="No"); g.edge("t_err", "t3", style="dashed")
    g.edge("t5", "g2"); g.edge("g2", "t6", label="Sí"); g.edge("g2", "t8", label="No")
    g.edge("t8", "fin_no")
    g.edge("t6", "t7"); g.edge("t7", "t9"); g.edge("t9", "fin_ok")
    return _guardar(g)


def bpmn_paquetes():
    g = _base("bpmn_paquetes", rankdir="LR", nodesep="0.35", ranksep="0.45")
    with g.subgraph(name="cluster_adm") as c:
        c.attr(label="Administrador", style="filled", color="#999999", fillcolor="#F4F8FF")
        c.attr("node", shape="box", style="rounded,filled", fillcolor="#FFFFFF")
        c.node("ini", "", shape="circle", width="0.3", style="filled", fillcolor="#C6E0B4")
        c.node("a1", "Iniciar sesión\n(rol admin)")
        c.node("a2", "Seleccionar\ndestinos")
        c.node("a3", "Definir nombre,\nfechas y cupos")
        c.node("a4", "Corregir datos")
        c.node("a5", "Ver paquete creado\ny costo por persona")
        c.node("fin", "", shape="doublecircle", width="0.3", style="filled", fillcolor="#F4B183")
    with g.subgraph(name="cluster_sis") as s:
        s.attr(label="Sistema Viajes Aventura", style="filled", color="#999999", fillcolor="#FFFBF0")
        s.attr("node", shape="box", style="rounded,filled", fillcolor="#FFFFFF")
        s.node("s1", "Verificar\nrol admin")
        s.node("s2", "Validar nombre,\nfechas y cupos")
        s.node("g1", "¿Datos\nválidos?", shape="diamond", style="filled", fillcolor="#FFE699")
        s.node("s3", "Calcular costo\n(suma + 10 %)")
        s.node("s4", "Guardar paquete y\nrelación con destinos")
    g.edge("ini", "a1"); g.edge("a1", "a2"); g.edge("a2", "a3"); g.edge("a3", "s1")
    g.edge("s1", "s2"); g.edge("s2", "g1"); g.edge("g1", "a4", label="No")
    g.edge("a4", "a3", style="dashed"); g.edge("g1", "s3", label="Sí")
    g.edge("s3", "s4"); g.edge("s4", "a5"); g.edge("a5", "fin")
    return _guardar(g)


# ------------------------------------------------------------------ ER y arquitectura
def modelo_er():
    g = _base("modelo_datos", rankdir="TB", nodesep="0.6", ranksep="0.9")
    g.attr("node", shape="record", style="filled", fillcolor="#E8F0FE")
    g.node("usuarios", "{usuarios|PK id\\lnombre\\lemail (UNIQUE)\\lpassword_hash\\lrol\\lintentos_fallidos\\lbloqueado_hasta\\l}")
    g.node("destinos", "{destinos|PK id\\lnombre (UNIQUE)\\lpais\\ldescripcion\\lcosto_base\\l}")
    g.node("paquetes", "{paquetes|PK id\\lnombre\\lfecha_inicio\\lfecha_fin\\lcupos_totales\\lcupos_disponibles\\l}")
    g.node("pd", "{paquete_destinos|PK,FK paquete_id\\lPK,FK destino_id\\l}", fillcolor="#E2F0D9")
    g.node("reservas", "{reservas|PK id\\lFK usuario_id\\lFK paquete_id\\lpersonas\\ltotal\\lestado\\lfecha_reserva\\l}")
    g.edge("paquetes", "pd", arrowhead="crow", arrowtail="tee", dir="both", label="  1:N CASCADE")
    g.edge("destinos", "pd", arrowhead="crow", arrowtail="tee", dir="both", label="  1:N RESTRICT")
    g.edge("usuarios", "reservas", arrowhead="crow", arrowtail="tee", dir="both", label="  1:N")
    g.edge("paquetes", "reservas", arrowhead="crow", arrowtail="tee", dir="both", label="  1:N")
    return _guardar(g)


def arquitectura():
    g = _base("arquitectura", rankdir="TB", nodesep="0.4", ranksep="0.5")
    g.attr("node", shape="box", style="filled", width="4.6")
    g.node("p", "Presentación  ·  main.py (menú de consola, getpass)", fillcolor="#FFF2CC")
    g.node("s", "Servicios  ·  servicios.py (reglas de negocio, autenticación, autorización)", fillcolor="#E8F0FE")
    g.node("r", "Repositorios  ·  repositorios.py (consultas parametrizadas)", fillcolor="#E2F0D9")
    g.node("d", "Persistencia  ·  db.py → SQLite (viajes_aventura.db)", fillcolor="#F8CBAD")
    g.node("t", "Transversales: modelos.py · validaciones.py · seguridad.py (bcrypt) · errores.py",
           fillcolor="#EDEDED", style="filled,dashed")
    g.edge("p", "s"); g.edge("s", "r"); g.edge("r", "d")
    g.edge("t", "s", style="dashed", constraint="false")
    return _guardar(g)


def generar_todos():
    return {
        "casos": casos_de_uso(), "dominio": clases_dominio(), "capas": clases_capas(),
        "bpmn_reserva": bpmn_reserva(), "bpmn_paquetes": bpmn_paquetes(),
        "er": modelo_er(), "arq": arquitectura(),
    }


if __name__ == "__main__":
    for k, v in generar_todos().items():
        print(k, "->", v)
