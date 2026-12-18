"""Genera el Informe Técnico Grupal (Word) de la ES4 - TI3021.
Uso:  python generar_informe.py
Produce: Informe_Tecnico_Viajes_Aventura.docx  (y la carpeta diagramas/)
"""
import re
import subprocess
import sys

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import diagramas

SALIDA = "Informe_Tecnico_Viajes_Aventura.docx"
AZUL = RGBColor(0x1F, 0x3A, 0x5F)
ARCHIVOS_CODIGO = ["db.py", "errores.py", "validaciones.py", "modelos.py", "seguridad.py",
                   "repositorios.py", "servicios.py", "main.py", "test_sistema.py"]


# ----------------------------------------------------------------- utilidades docx
def sombrear(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def repetir_encabezado(fila):
    trPr = fila._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def campo(parrafo, instruccion):
    """Inserta un campo de Word (PAGE, TOC, ...)."""
    run = parrafo.add_run()
    for tipo, texto in (("begin", None), (None, instruccion), ("separate", None),
                        (None, "Haga clic derecho → Actualizar campo"), ("end", None)):
        if tipo:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
            run._r.append(el)
        elif texto == instruccion:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instruccion
            run._r.append(el)
        else:
            t = OxmlElement("w:t")
            t.text = texto
            run._r.append(t)


class Informe:
    def __init__(self):
        self.doc = Document()
        self._estilos()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)   # carta
        sec.left_margin = sec.right_margin = Cm(2.5)
        sec.top_margin = sec.bottom_margin = Cm(2.3)
        pie = sec.footer.paragraphs[0]
        pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = pie.add_run("TI3021 · Programación Orientada a Objeto Seguro · Viajes Aventura · Página ")
        r.font.size = Pt(8)
        campo(pie, "PAGE")
        self.n_fig = 0
        self.n_tab = 0

    def _estilos(self):
        st = self.doc.styles
        st["Normal"].font.name = "Calibri"
        st["Normal"].font.size = Pt(11)
        st["Normal"].paragraph_format.space_after = Pt(6)
        for nivel, tam in ((1, 16), (2, 13), (3, 11.5)):
            h = st[f"Heading {nivel}"]
            h.font.name = "Calibri"
            h.font.size = Pt(tam)
            h.font.bold = True
            h.font.color.rgb = AZUL
            h.paragraph_format.space_before = Pt(14 if nivel == 1 else 10)
            h.paragraph_format.space_after = Pt(4)
            h.paragraph_format.keep_with_next = True
            rpr = h.element.get_or_add_rPr()
            fuentes = rpr.find(qn("w:rFonts"))
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                fuentes.set(qn(a), "Calibri")
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if fuentes.get(qn(a)) is not None:
                    del fuentes.attrib[qn(a)]

    # --- bloques
    def h(self, texto, nivel=1):
        self.doc.add_heading(texto, level=nivel)

    def p(self, texto, negrita=False, cursiva=False, align=None):
        par = self.doc.add_paragraph()
        self._runs(par, texto, negrita, cursiva)
        if align:
            par.alignment = align
        return par

    def _runs(self, par, texto, negrita=False, cursiva=False):
        """Soporta **negrita** en línea."""
        for i, trozo in enumerate(re.split(r"\*\*(.+?)\*\*", texto)):
            if trozo:
                r = par.add_run(trozo)
                r.bold = negrita or (i % 2 == 1)
                r.italic = cursiva

    def lista(self, items, estilo="List Bullet"):
        for it in items:
            self._runs(self.doc.add_paragraph(style=estilo), it)

    def tabla(self, encabezados, filas, anchos_cm, titulo=None, tam=9.5):
        if titulo:
            self.n_tab += 1
            c = self.p(f"Tabla {self.n_tab}. {titulo}", negrita=True)
            c.paragraph_format.keep_with_next = True
            c.paragraph_format.space_after = Pt(2)
            for r in c.runs:
                r.font.size = Pt(9.5)
        t = self.doc.add_table(rows=1, cols=len(encabezados))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for i, e in enumerate(encabezados):
            c = t.rows[0].cells[i]
            c.text = ""
            run = c.paragraphs[0].add_run(e)
            run.bold = True
            run.font.size = Pt(tam)
            run.font.color.rgb = RGBColor(255, 255, 255)
            sombrear(c, "1F3A5F")
        repetir_encabezado(t.rows[0])
        for n, fila in enumerate(filas):
            celdas = t.add_row().cells
            for i, valor in enumerate(fila):
                celdas[i].text = ""
                par = celdas[i].paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                self._runs(par, str(valor))
                for r in par.runs:
                    r.font.size = Pt(tam)
                if n % 2:
                    sombrear(celdas[i], "F2F6FB")
        for i, w in enumerate(anchos_cm):
            t.columns[i].width = Cm(w)
        for fila in t.rows:
            for i, w in enumerate(anchos_cm):
                fila.cells[i].width = Cm(w)
        lay = OxmlElement("w:tblLayout")
        lay.set(qn("w:type"), "fixed")
        t._tbl.tblPr.append(lay)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def figura(self, ruta, leyenda, ancho_cm=15.5, alto_max_cm=17):
        from PIL import Image
        w, h = Image.open(ruta).size
        ancho = min(ancho_cm, alto_max_cm * w / h)
        self.doc.add_picture(ruta, width=Cm(ancho))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
        self.n_fig += 1
        c = self.p(f"Figura {self.n_fig}. {leyenda}", cursiva=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        for r in c.runs:
            r.font.size = Pt(9)

    def _nueva_seccion(self, horizontal):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        ancho, alto = Cm(21.59), Cm(27.94)
        if horizontal:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = alto, ancho
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width, sec.page_height = ancho, alto
        sec.left_margin = sec.right_margin = Cm(2.5)
        sec.top_margin = sec.bottom_margin = Cm(2.0 if horizontal else 2.3)

    def horizontal(self):
        self._nueva_seccion(True)

    def vertical(self):
        self._nueva_seccion(False)

    def salto(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def codigo(self, ruta):
        self.h(ruta, 3)
        with open(ruta, encoding="utf-8") as f:
            for linea in f.read().rstrip().split("\n"):
                par = self.doc.add_paragraph()
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.0
                r = par.add_run(linea if linea else " ")
                r.font.name = "Consolas"
                r._r.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Consolas")
                r.font.size = Pt(7.5)

    def guardar(self):
        # Pide a Word actualizar el índice al abrir.
        cfg = self.doc.settings.element
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        cfg.append(upd)
        self.doc.save(SALIDA)


# ----------------------------------------------------------------- pruebas reales
def ejecutar_pruebas():
    r = subprocess.run([sys.executable, "-m", "unittest", "-v"], capture_output=True, text=True)
    filas = []
    for m in re.finditer(r"(test_\w+) \(test_sistema\.(\w+)\.\w+\)\s*\.\.\. (\w+)", r.stderr):
        filas.append((m.group(2), m.group(1), "Aprobada" if m.group(3) == "ok" else m.group(3)))
    resumen = re.search(r"Ran (\d+) tests? in ([\d.]+)s", r.stderr)
    return filas, (resumen.group(1), resumen.group(2)) if resumen else ("?", "?")


# ----------------------------------------------------------------- contenido
def construir():
    img = diagramas.generar_todos()
    pruebas, (n_pruebas, segundos) = ejecutar_pruebas()
    inf = Informe()
    d = inf.doc

    # ---- Portada
    for _ in range(4):
        d.add_paragraph()
    t = inf.p("INFORME TÉCNICO GRUPAL", negrita=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    t.runs[0].font.size = Pt(26)
    t.runs[0].font.color.rgb = AZUL
    s = inf.p("Desarrollo de Software para una Agencia de Viajes — “Viajes Aventura”",
              align=WD_ALIGN_PARAGRAPH.CENTER)
    s.runs[0].font.size = Pt(15)
    d.add_paragraph()
    inf.tabla(["Campo", "Detalle"], [
        ["Asignatura", "TI3021 · Programación Orientada a Objeto Seguro"],
        ["Evaluación", "Evaluación Sumativa 4 (ES4) · Unidad 4 · 30 %"],
        ["Carrera", "Analista Programador"],
        ["Equipo", "[Nombre Integrante 1 — Líder de Proyecto]\n[Nombre Integrante 2]\n[Nombre Integrante 3]"],
        ["Docente", "[Nombre del docente]"],
        ["Fecha de entrega", "[Semana 18 · dd/mm/aaaa]"],
    ], [4, 11.5], tam=10.5)
    inf.salto()

    # ---- Índice
    inf.h("Índice")
    campo(d.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u')
    inf.salto()

    # ---- 1. Introducción
    inf.h("1. Introducción y contexto")
    inf.p("“Viajes Aventura” es una agencia de viajes emergente dedicada a la planificación y venta de "
          "servicios turísticos. Hoy opera sin un sistema informatizado, lo que produce: falta de control "
          "de los destinos disponibles, dificultades para gestionar paquetes, problemas de registro y "
          "seguimiento de reservas, riesgo en el manejo de datos sensibles de clientes y procesos manuales "
          "poco eficientes.")
    inf.p("Este informe documenta la solución desarrollada en Python: un sistema de consola con "
          "arquitectura en capas, programación orientada a objetos, persistencia en SQLite, autenticación "
          "con contraseñas protegidas mediante bcrypt, control de acceso por roles y una batería de "
          f"{n_pruebas} pruebas automáticas. Se cubren los cinco criterios de la unidad (4.1.1 a 4.1.5).")
    inf.h("1.1 Objetivo general", 2)
    inf.p("Desarrollar una solución de software segura que permita gestionar destinos, paquetes turísticos "
          "y reservas de clientes de Viajes Aventura, con persistencia de datos y acceso autenticado.")
    inf.h("1.2 Objetivos específicos", 2)
    inf.lista([
        "Levantar y priorizar los requerimientos funcionales y no funcionales (criterio 4.1.1).",
        "Modelar la solución con UML y BPMN (4.1.2).",
        "Planificar el trabajo con Scrum: roles, Product Backlog y Sprints (4.1.3).",
        "Implementar CRUD con persistencia aplicando criterio técnico sobre el código sugerido por IA (4.1.4).",
        "Implementar acceso seguro con librerías oficiales y validación rigurosa de credenciales (4.1.5).",
    ])
    inf.h("1.3 Alcance", 2)
    inf.p("Incluye gestión de destinos, paquetes y reservas, registro/autenticación de usuarios y roles "
          "(cliente y administrador). No incluye pasarela de pago, notificaciones por correo ni interfaz "
          "web; se consideran líneas de trabajo futuro (sección 10).")

    # ---- 2. Requerimientos
    inf.h("2. Identificación de requerimientos (4.1.1)")
    inf.p("Los requerimientos se obtuvieron analizando la situación de evaluación. Se priorizan con la "
          "técnica **MoSCoW**: **M**ust (imprescindible), **S**hould (importante), **C**ould (deseable).")
    inf.h("2.1 Requerimientos funcionales", 2)
    rf = [
        ["RF-01", "Registrar nuevos destinos turísticos (nombre, país, descripción, costo base).", "Must", "Un destino válido queda guardado y aparece en el listado."],
        ["RF-02", "Modificar la información de un destino existente.", "Must", "Los cambios se reflejan en el listado; no alteran reservas pasadas."],
        ["RF-03", "Eliminar destinos existentes.", "Must", "Se elimina si no pertenece a un paquete; si pertenece, se informa el motivo."],
        ["RF-04", "Listar los destinos disponibles.", "Must", "Se muestran todos los destinos ordenados por nombre."],
        ["RF-05", "Crear paquetes combinando múltiples destinos.", "Must", "Un paquete admite 1 o más destinos."],
        ["RF-06", "Definir fechas y cupos del paquete.", "Must", "Fecha fin ≥ inicio; inicio no puede estar en el pasado; cupos ≥ 1."],
        ["RF-07", "Consultar disponibilidad de paquetes.", "Must", "Solo se listan paquetes futuros con cupos > 0."],
        ["RF-08", "Calcular el costo según los destinos seleccionados.", "Must", "Costo = suma de destinos + 10 % de gestión; sin duplicar destinos."],
        ["RF-09", "Permitir que los usuarios se registren.", "Must", "Email único y contraseña conforme a la política."],
        ["RF-10", "Autenticar usuarios (inicio de sesión).", "Must", "Solo ingresa con credenciales correctas; error genérico si fallan."],
        ["RF-11", "Realizar reservas de paquetes.", "Must", "Se descuentan cupos y se calcula el total en el servidor."],
        ["RF-12", "Almacenar las reservas en base de datos.", "Must", "La reserva persiste tras cerrar el programa."],
        ["RF-13", "Consultar el historial de reservas.", "Must", "Cada cliente ve solo sus reservas; el administrador ve todas."],
        ["RF-14", "Cancelar una reserva y liberar cupos.", "Should", "Solo el dueño (o admin); cupos se restituyen una sola vez."],
        ["RF-15", "Validar los datos ingresados por el usuario.", "Must", "Datos inválidos se rechazan con mensaje claro."],
        ["RF-16", "Restringir operaciones administrativas por rol.", "Must", "Un cliente no puede gestionar destinos ni paquetes."],
    ]
    inf.tabla(["ID", "Requerimiento", "Prioridad", "Criterio de aceptación"], rf, [1.4, 6.3, 1.7, 6.1],
              "Requerimientos funcionales")
    inf.h("2.2 Requerimientos no funcionales", 2)
    rnf = [
        ["RNF-01", "Seguridad", "Contraseñas almacenadas con bcrypt (sal + costo 12); nunca en texto plano.", "Must"],
        ["RNF-02", "Seguridad", "Consultas SQL parametrizadas; bloqueo de cuenta tras 5 intentos fallidos (5 min).", "Must"],
        ["RNF-03", "Confidencialidad", "Mensajes de error genéricos en login; contraseña no visible al escribirla (getpass).", "Must"],
        ["RNF-04", "Integridad", "Operaciones críticas atómicas (transacciones) y claves foráneas activas.", "Must"],
        ["RNF-05", "Mantenibilidad", "Arquitectura en capas, POO, módulos con responsabilidad única y PEP 8.", "Must"],
        ["RNF-06", "Calidad / Testabilidad", f"Pruebas automatizadas (unittest) sobre reglas de negocio y seguridad ({n_pruebas} pruebas).", "Must"],
        ["RNF-07", "Portabilidad", "Python 3.10+ y SQLite embebido: sin servidor de base de datos.", "Should"],
        ["RNF-08", "Usabilidad", "Menús de consola claros y mensajes de error comprensibles.", "Should"],
        ["RNF-09", "Rendimiento", "Operaciones de consulta y registro en menos de 1 s (excluye el hash bcrypt, ~0,3 s por diseño).", "Could"],
    ]
    inf.tabla(["ID", "Categoría", "Descripción", "Prioridad"], rnf, [1.5, 3.2, 9.3, 1.5],
              "Requerimientos no funcionales")
    inf.h("2.3 Nota sobre costos", 2)
    inf.p("La situación de evaluación pide “definir fechas y costos asociados”. Se decidió que el costo de un "
          "paquete **no se digita manualmente**: se deriva de los destinos que lo componen (RF-08), lo que "
          "evita inconsistencias. El 10 % de gestión es una constante de negocio (MARGEN_AGENCIA en modelos.py).")

    # ---- 3. Modelado
    inf.h("3. Modelado de la solución (4.1.2)")
    inf.h("3.1 Diagrama de casos de uso (UML)", 2)
    inf.p("Actores: **Cliente** (se registra, consulta y reserva) y **Administrador** (gestiona destinos y "
          "paquetes). Todos los casos de uso, salvo CU-01 y CU-02, exigen sesión iniciada (CU-02).")
    inf.figura(img["casos"], "Diagrama de casos de uso del sistema.", alto_max_cm=15)
    inf.h("3.2 Diagrama de clases (UML)", 2)
    inf.p("El dominio se representa con cuatro clases. **Paquete** agrega uno o más **Destino**; **Usuario** "
          "realiza muchas **Reserva**; cada **Reserva** corresponde a un **Paquete**. Cada clase valida su "
          "propio estado (encapsulamiento) y **Paquete** encapsula el cálculo de costo y disponibilidad.")
    inf.figura(img["dominio"], "Diagrama de clases del dominio.", ancho_cm=16.3)
    inf.p("La capa de servicios orquesta las reglas de negocio y los repositorios encapsulan el acceso a la base "
          "de datos, de modo que la interfaz no conoce SQL.")
    inf.figura(img["capas"], "Diagrama de clases de servicios, repositorios y persistencia.", alto_max_cm=14)
    inf.horizontal()
    inf.h("3.3 Procesos de negocio (BPMN)", 2)
    inf.p("**Proceso de reserva.** El cliente se autentica, consulta paquetes y solicita una reserva. El sistema "
          "valida los datos, verifica fecha y cupos, calcula el total en el servidor y, en una única "
          "transacción, descuenta cupos y guarda la reserva.")
    inf.figura(img["bpmn_reserva"], "BPMN — Flujo de reserva de un paquete turístico.", ancho_cm=23, alto_max_cm=8)
    inf.p("**Proceso de gestión de paquetes.** El administrador selecciona destinos y define nombre, fechas y "
          "cupos; el sistema verifica su rol, valida los datos, calcula el costo y guarda el paquete.")
    inf.figura(img["bpmn_paquetes"], "BPMN — Flujo de creación de un paquete turístico.", ancho_cm=21, alto_max_cm=8)
    inf.vertical()
    inf.h("3.4 Modelo de datos", 2)
    inf.figura(img["er"], "Modelo entidad-relación (SQLite).", ancho_cm=13.5)
    inf.p("**Decisiones de integridad:** paquete_destinos usa ON DELETE RESTRICT hacia destinos (no se puede "
          "borrar un destino en uso) y reservas usa RESTRICT hacia usuarios y paquetes (se preserva el "
          "historial). Al eliminar un paquete sin reservas, sus relaciones se eliminan en cascada.")
    inf.h("3.5 Arquitectura", 2)
    inf.figura(img["arq"], "Arquitectura en capas de la solución.", ancho_cm=14)
    inf.h("3.6 Trazabilidad requerimientos → modelo → código → pruebas", 2)
    traza = [
        ["RF-01 a RF-04", "CU-07 · Destino", "DestinoServicio / DestinoRepo", "TestDestinos"],
        ["RF-05, RF-06, RF-08", "CU-08, CU-09 · Paquete", "PaqueteServicio.crear / calcular_costo", "test_costo_incluye_margen, test_fechas_invalidas"],
        ["RF-07", "CU-03 · Paquete", "Paquete.hay_disponibilidad, PaqueteServicio.disponibles", "test_reserva_descuenta_cupos"],
        ["RF-09, RF-10", "CU-01, CU-02 · Usuario", "AuthServicio.registrar / login", "TestAutenticacion"],
        ["RF-11, RF-12", "CU-04 · Reserva", "ReservaServicio.reservar, ReservaRepo", "test_sobreventa_rechazada"],
        ["RF-13, RF-14", "CU-05, CU-06, CU-10", "ReservaServicio.historial / cancelar / todas", "test_historial_y_cancelacion, test_no_cancela_reserva_ajena"],
        ["RF-15", "Todas las clases", "validaciones.py y __post_init__ de modelos", "test_validacion_costo, test_cantidad_personas_invalida"],
        ["RF-16", "Actores Cliente/Admin", "servicios.exigir_admin", "test_cliente_no_puede_gestionar"],
    ]
    inf.tabla(["Requerimiento", "Modelo UML/BPMN", "Código", "Prueba"], traza, [3.0, 3.8, 5.2, 4.5],
              "Matriz de trazabilidad")

    # ---- 4. Ágil
    inf.h("4. Planificación ágil con Scrum (4.1.3)")
    inf.h("4.1 Roles", 2)
    inf.tabla(["Rol", "Responsable", "Responsabilidades"], [
        ["Product Owner", "[Docente / cliente simulado]", "Define y valida los requerimientos del negocio."],
        ["Líder de Proyecto / Scrum Master", "[Integrante 1]", "Coordina, convoca reuniones de seguimiento, supervisa tareas y comunica avances al docente."],
        ["Desarrollador (backend y BD)", "[Integrante 2]", "Persistencia, repositorios, servicios, pruebas."],
        ["Desarrollador (seguridad e interfaz)", "[Integrante 3]", "Autenticación, validaciones, menús de consola."],
    ], [4.3, 4.2, 8.0], "Roles del equipo (completar nombres)")
    inf.h("4.2 Product Backlog priorizado", 2)
    hu = [
        ["HU-01", "Como cliente quiero registrarme y autenticarme para reservar de forma segura.", "RF-09, RF-10", "1", "8", "Must"],
        ["HU-02", "Como administrador quiero gestionar destinos (CRUD).", "RF-01–04", "2", "8", "Must"],
        ["HU-03", "Como sistema quiero validar todo dato de entrada.", "RF-15", "2", "5", "Must"],
        ["HU-04", "Como administrador quiero crear paquetes con varios destinos, fechas y cupos.", "RF-05, 06", "3", "8", "Must"],
        ["HU-05", "Como usuario quiero ver el costo calculado de un paquete.", "RF-08", "3", "3", "Must"],
        ["HU-06", "Como cliente quiero consultar paquetes disponibles.", "RF-07", "3", "3", "Must"],
        ["HU-07", "Como cliente quiero reservar un paquete.", "RF-11, 12", "3", "8", "Must"],
        ["HU-08", "Como cliente quiero ver mi historial de reservas.", "RF-13", "3", "3", "Must"],
        ["HU-09", "Como sistema quiero restringir funciones por rol y proteger credenciales.", "RF-16, RNF-01–03", "3", "8", "Must"],
        ["HU-10", "Como cliente quiero cancelar una reserva y liberar cupos.", "RF-14", "4", "3", "Should"],
        ["HU-11", "Como equipo queremos pruebas automáticas e informe técnico.", "RNF-06", "4", "5", "Must"],
    ]
    inf.tabla(["ID", "Historia de usuario", "Requisito", "Sprint", "Pts", "Prior."], hu,
              [1.3, 8.2, 2.5, 1.3, 1.1, 1.6], "Product Backlog (puntos de historia en escala Fibonacci)")
    inf.h("4.3 Sprint Backlog y cronograma", 2)
    inf.tabla(["Sprint", "Semana", "Objetivo", "Entregables"], [
        ["Sprint 1", "15", "Análisis y diseño", "Requerimientos, UML, BPMN, modelo de datos, esquema SQLite, backlog."],
        ["Sprint 2", "16", "Núcleo con persistencia", "Capa de datos, modelos, validaciones, CRUD de destinos, registro/login (HU-01 a HU-03)."],
        ["Sprint 3", "17", "Negocio y seguridad", "Paquetes, costos, reservas, historial, roles y bloqueo de cuentas (HU-04 a HU-09)."],
        ["Sprint 4", "18", "Cierre y entrega", f"Cancelaciones, {n_pruebas} pruebas, revisión de seguridad, informe y defensa (HU-10, HU-11)."],
    ], [2.0, 1.8, 3.9, 8.8], "Sprint Backlog (4 semanas · 1 sprint por semana)")
    inf.h("4.4 Definición de Terminado (DoD)", 2)
    inf.lista([
        "El código cumple el diseño UML y pasa todas las pruebas automáticas.",
        "Todo dato de entrada es validado y toda consulta SQL es parametrizada.",
        "Otro integrante revisó el código (revisión entre pares) y entiende lo que hace.",
        "Si hubo apoyo de IA, el código fue analizado, ajustado y justificado.",
    ])
    inf.h("4.5 Ceremonias", 2)
    inf.p("Planning al inicio de cada sprint, reunión de seguimiento breve dos veces por semana dirigida por el "
          "Líder de Proyecto, Review con el Product Owner y Retrospectiva al cierre de cada sprint.")

    # ---- 5. Desarrollo
    inf.h("5. Desarrollo en Python con persistencia (4.1.4)")
    inf.h("5.1 Estructura del proyecto", 2)
    inf.tabla(["Archivo", "Responsabilidad"], [
        ["main.py", "Interfaz de consola: menús de cliente y administrador."],
        ["servicios.py", "Reglas de negocio, autenticación, autorización, bloqueo de cuentas."],
        ["repositorios.py", "Acceso a datos (DAO) con consultas parametrizadas y transacciones."],
        ["db.py", "Esquema SQLite y gestor de transacciones (Database)."],
        ["modelos.py", "Clases de dominio: Usuario, Destino, Paquete, Reserva."],
        ["validaciones.py", "Validación y saneamiento de entradas."],
        ["seguridad.py", "Hash y verificación de contraseñas (bcrypt)."],
        ["errores.py", "Jerarquía de excepciones controladas."],
        ["test_sistema.py", f"{n_pruebas} pruebas automáticas."],
        ["diagramas.py / generar_informe.py", "Generan los diagramas y este informe desde Python."],
    ], [5, 11.5], "Módulos de la solución")
    inf.h("5.2 Principios de POO aplicados", 2)
    inf.lista([
        "**Encapsulamiento:** cada modelo valida sus datos en __post_init__; Paquete encapsula costo y disponibilidad.",
        "**Abstracción y responsabilidad única:** presentación, servicios, repositorios y persistencia están separados.",
        "**Composición:** un Paquete contiene una lista de Destino; los servicios componen repositorios.",
        "**Manejo de excepciones propio:** jerarquía derivada de ViajesError; la interfaz nunca muestra trazas internas.",
    ])
    inf.h("5.3 Persistencia", 2)
    inf.p("Se usa SQLite mediante el módulo estándar sqlite3. Cada operación se ejecuta en una transacción "
          "(commit si todo sale bien, rollback si hay error) y con claves foráneas activadas. La reserva es el "
          "caso más delicado: descontar cupos y registrar la reserva ocurre de forma **atómica** con un "
          "UPDATE condicional (… WHERE cupos_disponibles >= ?), lo que evita sobreventa incluso con "
          "usuarios concurrentes. El total de la reserva se guarda como **instantánea** de precio, de modo que "
          "cambiar el costo de un destino después no altera el historial.")
    inf.h("5.4 CRUD implementado", 2)
    inf.tabla(["Entidad", "Create", "Read", "Update", "Delete"], [
        ["Destino", "DestinoServicio.crear", "listar / obtener", "modificar", "eliminar (con restricción)"],
        ["Paquete", "PaqueteServicio.crear", "listar / disponibles / obtener", "—", "eliminar (sin reservas)"],
        ["Reserva", "ReservaServicio.reservar", "historial / todas", "cancelar (cambio de estado)", "— (se conserva historial)"],
        ["Usuario", "AuthServicio.registrar", "login", "bloqueo / reinicio de intentos", "—"],
    ], [2.2, 3.5, 4.0, 3.5, 3.3], "Operaciones CRUD por entidad")

    # ---- 6. Seguridad
    inf.h("6. Acceso seguro a la solución (4.1.5)")
    inf.h("6.1 Medidas implementadas", 2)
    inf.tabla(["Amenaza (OWASP)", "Medida", "Ubicación"], [
        ["Almacenamiento inseguro de credenciales", "bcrypt con sal automática y costo 12 (librería de PyPI). Nunca se guarda ni muestra la clave.", "seguridad.py"],
        ["Fuerza bruta", "Bloqueo de 5 min tras 5 intentos fallidos.", "AuthServicio.login"],
        ["Enumeración de usuarios", "Mensaje único “Credenciales inválidas” y verificación contra hash ficticio para igualar tiempos.", "AuthServicio.login"],
        ["Inyección SQL", "Todas las consultas usan parámetros (?) — jamás concatenación.", "repositorios.py"],
        ["Contraseñas débiles", "Política: 8–64 caracteres, mayúscula, minúscula, dígito y símbolo.", "validaciones.password"],
        ["Control de acceso roto", "exigir_admin() en toda operación administrativa; el cliente solo accede a sus reservas (control por objeto).", "servicios.py"],
        ["Manipulación de precios", "El total se calcula en el servidor, nunca viene del usuario.", "ReservaServicio.reservar"],
        ["Datos de entrada maliciosos", "Saneamiento Unicode, rechazo de caracteres de control, límites de largo y rango.", "validaciones.py"],
        ["Exposición de secretos", "No hay credenciales en el código: el administrador se crea en la primera ejecución. Contraseña con getpass (sin eco).", "main.py"],
        ["Fugas por errores", "Solo se muestran excepciones controladas; los detalles internos no llegan al usuario.", "main.py (_guardar)"],
        ["Pérdida de integridad", "Transacciones, CHECK y claves foráneas.", "db.py"],
    ], [4.0, 8.5, 4.0], "Controles de seguridad")
    inf.h("6.2 Librerías oficiales", 2)
    inf.p("Solo se usan módulos de la biblioteca estándar de Python (sqlite3, unittest, getpass, re, datetime) y "
          "**bcrypt**, publicada en el repositorio oficial PyPI (se instala con pip install bcrypt, versión "
          "fijada con un mínimo en requirements.txt). Graphviz y python-docx se emplean únicamente para "
          "generar la documentación, no forman parte del sistema en ejecución.")
    inf.h("6.3 Limitaciones reconocidas", 2)
    inf.lista([
        "SQLite sin cifrado en reposo: en producción se recomendaría cifrar el disco o usar un motor con TDE.",
        "No hay doble factor de autenticación ni caducidad de sesión (la sesión vive mientras corre el programa).",
        "El bloqueo de cuenta puede usarse para denegar acceso a un usuario legítimo; se mitiga con tiempo corto.",
        "No se registran logs de auditoría; sería el siguiente paso.",
    ])

    # ---- 7. IA
    inf.h("7. Uso crítico de herramientas de inteligencia artificial")
    inf.p("La IA se usó como apoyo de codificación. A continuación se documentan decisiones concretas de "
          "análisis técnico sobre propuestas habituales de estas herramientas. **Cada integrante debe poder "
          "explicar y defender estas decisiones, y completar la tabla “Registro de prompts” con los prompts reales usados.**")
    inf.tabla(["Propuesta típica de la IA", "Análisis técnico", "Decisión"], [
        ["Guardar la contraseña con hashlib.sha256.", "SHA-256 es rápido y sin sal por defecto: vulnerable a fuerza bruta y tablas arcoíris.", "**Descartada.** Se usa bcrypt (sal + costo configurable)."],
        ["Armar el SQL con f-strings.", "Permite inyección SQL.", "**Descartada.** Consultas parametrizadas."],
        ["Reservar leyendo cupos y luego escribiendo.", "Condición de carrera: dos clientes podrían reservar el último cupo.", "**Modificada.** UPDATE condicional atómico en una transacción."],
        ["Mensajes distintos: “usuario no existe” / “clave incorrecta”.", "Permite descubrir qué correos están registrados.", "**Modificada.** Mensaje genérico + hash ficticio."],
        ["Recibir el precio total desde la interfaz.", "El usuario podría manipularlo.", "**Modificada.** Cálculo en el servidor."],
        ["ON DELETE CASCADE en todas las relaciones.", "Borrar un destino o usuario destruiría historial de reservas.", "**Modificada.** RESTRICT para proteger la integridad."],
        ["Pedir la contraseña con input().", "Queda visible en pantalla.", "**Modificada.** getpass."],
    ], [5.0, 6.3, 5.2], "Evaluación crítica de propuestas de IA")
    inf.tabla(["Fecha", "Herramienta", "Prompt utilizado", "Resultado y ajuste realizado", "Integrante"], [
        ["", "", "", "", ""], ["", "", "", "", ""], ["", "", "", "", ""],
    ], [2.0, 2.5, 4.8, 5.2, 2.0], "Registro de prompts (completar por el equipo)")

    # ---- 8. Pruebas
    inf.h("8. Pruebas y resultados")
    inf.p(f"Se ejecutaron **{n_pruebas} pruebas automáticas** (python -m unittest -v) en {segundos} s. "
          "Resultado obtenido al generar este informe:")
    inf.tabla(["Clase de prueba", "Caso", "Resultado"], [list(f) for f in pruebas], [4.5, 8.5, 3.5],
              "Resultados de las pruebas automáticas", tam=9)

    # ---- 9. Instalación
    inf.h("9. Instalación y ejecución")
    inf.lista([
        "Instalar Python 3.10 o superior.",
        "Instalar dependencias: pip install -r requirements.txt",
        "Ejecutar el sistema: python main.py (la primera vez se solicita crear la cuenta de administrador).",
        "Ejecutar pruebas: python -m unittest -v",
        "Regenerar este informe: python generar_informe.py (requiere Graphviz instalado en el sistema).",
        "La base de datos se crea en viajes_aventura.db; se puede cambiar con la variable de entorno VIAJES_DB.",
    ], "List Number")

    # ---- 10. Conclusiones
    inf.h("10. Conclusiones y trabajo futuro")
    inf.p("La solución cubre los requerimientos de la agencia con una arquitectura clara, persistencia "
          "consistente y controles de seguridad verificables mediante pruebas. El uso de IA fue útil como "
          "acelerador, pero su valor dependió de revisar cada sugerencia con criterio técnico.")
    inf.p("**Trabajo futuro:** interfaz web (Flask/FastAPI), pagos, notificaciones por correo, doble factor, "
          "auditoría de acciones y migración a un motor de base de datos cliente-servidor.")

    # ---- Referencias
    inf.h("11. Referencias")
    for ref in [
        "Sánchez Palacio, A. (2025). ChatGPT y OpenAI: desarrollo y uso de herramientas de inteligencia artificial generativa. RA-MA Editorial.",
        "Jiménez de Parga, C. (2021). UML: arquitectura de aplicaciones en Java, C++ y Python (1.ª ed.). Ra-Ma.",
        "Cuevas Álvarez, A. (2016). Python 3. RA-MA Editorial.",
        "Python Software Foundation. Documentación de sqlite3, unittest y getpass. https://docs.python.org/3/",
        "bcrypt (PyPI). https://pypi.org/project/bcrypt/",
        "OWASP Foundation. OWASP Top 10. https://owasp.org/www-project-top-ten/",
    ]:
        inf.p(ref)

    # ---- Anexo código
    inf.salto()
    inf.h("Anexo A. Código fuente")
    inf.p("Listado completo del código fuente entregado junto con este informe.")
    for archivo in ARCHIVOS_CODIGO:
        inf.codigo(archivo)

    inf.guardar()
    print("Informe generado:", SALIDA)


if __name__ == "__main__":
    construir()
