"""Pruebas automáticas:  python -m unittest -v"""
import os
import tempfile
import unittest
from datetime import date, timedelta

import seguridad
from db import Database
from errores import (AutenticacionError, AutorizacionError, NoEncontradoError,
                     ReglaNegocioError, ValidacionError)
from servicios import (AuthServicio, DestinoServicio, PaqueteServicio,
                       ReservaServicio)

PW = "Clave-Segura1!"


class BaseTest(unittest.TestCase):
    def setUp(self):
        fd, self.ruta = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        db = Database(self.ruta)
        self.auth, self.dest = AuthServicio(db), DestinoServicio(db)
        self.paq, self.res = PaqueteServicio(db), ReservaServicio(db)
        self.admin = self.auth.registrar("Ana Admin", "admin@viajes.cl", PW, "admin")
        self.cli = self.auth.registrar("Carlos Cliente", "carlos@mail.cl", PW)
        self.d1 = self.dest.crear(self.admin, "Torres del Paine", "Chile", "Trekking", 100000)
        self.d2 = self.dest.crear(self.admin, "Isla de Pascua", "Chile", "Moai", 200000)
        inicio = (date.today() + timedelta(days=30)).isoformat()
        fin = (date.today() + timedelta(days=37)).isoformat()
        self.pq = self.paq.crear(self.admin, "Chile Austral", inicio, fin, 5,
                                 [self.d1.id, self.d2.id])

    def tearDown(self):
        os.remove(self.ruta)


class TestAutenticacion(BaseTest):
    def test_hash_no_es_texto_plano(self):
        h = seguridad.hashear(PW)
        self.assertNotIn(PW, h)
        self.assertTrue(seguridad.verificar(PW, h))
        self.assertFalse(seguridad.verificar("otra", h))

    def test_login_ok_y_fallido(self):
        self.assertEqual(self.auth.login("carlos@mail.cl", PW).email, "carlos@mail.cl")
        with self.assertRaises(AutenticacionError):
            self.auth.login("carlos@mail.cl", "mala")
        with self.assertRaises(AutenticacionError):
            self.auth.login("noexiste@mail.cl", PW)

    def test_bloqueo_tras_intentos(self):
        for _ in range(5):
            with self.assertRaises(AutenticacionError):
                self.auth.login("carlos@mail.cl", "mala")
        with self.assertRaises(AutenticacionError) as ctx:
            self.auth.login("carlos@mail.cl", PW)   # ni la correcta entra
        self.assertIn("bloqueada", str(ctx.exception))

    def test_password_debil_y_email_invalido(self):
        with self.assertRaises(ValidacionError):
            self.auth.registrar("Pepe Perez", "pepe@mail.cl", "abc")
        with self.assertRaises(ValidacionError):
            self.auth.registrar("Pepe Perez", "no-es-email", PW)

    def test_email_duplicado(self):
        with self.assertRaises(ReglaNegocioError):
            self.auth.registrar("Otro Carlos", "carlos@mail.cl", PW)

    def test_sql_injection_en_login(self):
        with self.assertRaises(AutenticacionError):
            self.auth.login("' OR '1'='1", "x")


class TestDestinos(BaseTest):
    def test_crud(self):
        self.dest.modificar(self.admin, self.d1.id, "Paine", "Chile", "Parque", 120000)
        self.assertEqual(self.dest.obtener(self.d1.id).costo_base, 120000)
        self.assertEqual(len(self.dest.listar()), 2)

    def test_cliente_no_puede_gestionar(self):
        with self.assertRaises(AutorizacionError):
            self.dest.crear(self.cli, "X Lugar", "Chile", "", 1000)
        with self.assertRaises(AutorizacionError):
            self.dest.eliminar(self.cli, self.d1.id)

    def test_no_elimina_destino_en_paquete(self):
        with self.assertRaises(ReglaNegocioError):
            self.dest.eliminar(self.admin, self.d1.id)

    def test_elimina_destino_libre(self):
        d = self.dest.crear(self.admin, "Atacama", "Chile", "Desierto", 90000)
        self.dest.eliminar(self.admin, d.id)
        with self.assertRaises(NoEncontradoError):
            self.dest.obtener(d.id)

    def test_validacion_costo(self):
        with self.assertRaises(ValidacionError):
            self.dest.crear(self.admin, "Malo", "Chile", "", -5)


class TestPaquetesYReservas(BaseTest):
    def test_costo_incluye_margen(self):
        self.assertEqual(self.paq.calcular_costo([self.d1.id, self.d2.id]), 330000)
        self.assertEqual(self.pq.costo_por_persona(), 330000)

    def test_fechas_invalidas(self):
        with self.assertRaises(ValidacionError):
            self.paq.crear(self.admin, "Paquete X", "2030-05-10", "2030-05-01", 3, [self.d1.id])

    def test_reserva_descuenta_cupos(self):
        r = self.res.reservar(self.cli, self.pq.id, 2)
        self.assertEqual(r.total, 660000)
        self.assertEqual(self.paq.obtener(self.pq.id).cupos_disponibles, 3)

    def test_sobreventa_rechazada(self):
        self.res.reservar(self.cli, self.pq.id, 4)
        with self.assertRaises(ReglaNegocioError):
            self.res.reservar(self.cli, self.pq.id, 2)
        self.assertEqual(self.paq.obtener(self.pq.id).cupos_disponibles, 1)

    def test_historial_y_cancelacion(self):
        r = self.res.reservar(self.cli, self.pq.id, 2)
        self.assertEqual(len(self.res.historial(self.cli)), 1)
        self.res.cancelar(self.cli, r.id)
        self.assertEqual(self.paq.obtener(self.pq.id).cupos_disponibles, 5)
        with self.assertRaises(ReglaNegocioError):
            self.res.cancelar(self.cli, r.id)

    def test_no_cancela_reserva_ajena(self):
        otro = self.auth.registrar("Otra Persona", "otra@mail.cl", PW)
        r = self.res.reservar(self.cli, self.pq.id, 1)
        with self.assertRaises(NoEncontradoError):
            self.res.cancelar(otro, r.id)

    def test_cantidad_personas_invalida(self):
        for n in (0, -1, 11, "abc"):
            with self.assertRaises(ValidacionError):
                self.res.reservar(self.cli, self.pq.id, n)

    def test_cliente_no_ve_todas_las_reservas(self):
        with self.assertRaises(AutorizacionError):
            self.res.todas(self.cli)

    def test_precio_historico_no_cambia(self):
        r = self.res.reservar(self.cli, self.pq.id, 1)
        self.dest.modificar(self.admin, self.d1.id, "Torres del Paine", "Chile", "Trekking", 999999)
        self.assertEqual(self.res.historial(self.cli)[0].total, r.total)


if __name__ == "__main__":
    unittest.main()
