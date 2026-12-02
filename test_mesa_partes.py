import os
import tempfile
import unittest
from modelos import Establecimiento, ValidacionError
from Bitacora import Bitacora
from persistencia import RepositorioJSON
from gestor import MesaDePartes


class TestMesaDePartesDigital(unittest.TestCase):
    def setUp(self):
        """Crea un entorno aislado temporal para cada prueba sin ensuciar tus datos reales."""
        self.temp_dir = tempfile.TemporaryDirectory()
        ruta_log = os.path.join(self.temp_dir.name, "test_bitacora.log")
        ruta_json = os.path.join(self.temp_dir.name, "test_expedientes.json")
        self.bitacora = Bitacora(archivo_log=ruta_log)
        self.repo = RepositorioJSON(ruta_archivo=ruta_json)
        self.sistema = MesaDePartes(self.bitacora, self.repo)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_cp01_aprobacion_automatica_valida(self):
        est = Establecimiento("20123456789", "12345678", "Bodega Santa Rosa E.I.R.L.", "Jr. Cusco 456", "Bodega", 45.0)
        exp = self.sistema.procesar_solicitud(est, acepto_ddjj=True, recibo_pago="REC-0045821")
        self.assertEqual(exp.estado_tramite, "APROBADO_AUTOMATICAMENTE")
        self.assertEqual(exp.id_expediente, "EXP-2026-0001")
        self.assertEqual(exp.nro_licencia, "LIC-AUTOMATICA-00001")

    def test_cp02_y_h01_validacion_estricta_ruc_y_dni(self):
        with self.assertRaises(ValidacionError):
            Establecimiento("12345678901", "12345678", "Test", "Dir", "Bodega", 30)
        with self.assertRaises(ValidacionError):
            Establecimiento("20ABCDEFGHI", "12345678", "Test", "Dir", "Bodega", 30)
        with self.assertRaises(ValidacionError):
            Establecimiento("20123456789", "1234ABCD", "Test", "Dir", "Bodega", 30)

    def test_cp03_validacion_area_riesgo_bajo(self):
        with self.assertRaises(ValidacionError):
            Establecimiento("20123456789", "12345678", "Test", "Dir", "Bodega", 150)
        with self.assertRaises(ValidacionError):
            Establecimiento("20123456789", "12345678", "Test", "Dir", "Bodega", 0)

    def test_cp04_y_cp05_rechazo_sin_ddjj_o_sin_recibo(self):
        est = Establecimiento("20123456789", "12345678", "Bodega", "Dir", "Bodega", 40)
        exp_sin_ddjj = self.sistema.procesar_solicitud(est, acepto_ddjj=False, recibo_pago="REC-0001")
        exp_sin_recibo = self.sistema.procesar_solicitud(est, acepto_ddjj=True, recibo_pago="")
        self.assertEqual(exp_sin_ddjj.estado_tramite, "RECHAZADO")
        self.assertEqual(exp_sin_recibo.estado_tramite, "RECHAZADO")

    def test_h02_rechazo_no_borra_expediente_anterior(self):
        est1 = Establecimiento("20123456789", "12345678", "Bodega 1", "Jr. Cusco 456", "Bodega", 40)
        est2 = Establecimiento("20987654321", "87654321", "Bodega 2", "Av. Lima 789", "Bodega", 35)
        self.sistema.procesar_solicitud(est1, acepto_ddjj=True, recibo_pago="REC-0001")
        self.sistema.procesar_solicitud(est2, acepto_ddjj=False, recibo_pago="REC-0002")
        self.assertEqual(len(self.sistema.listar_todos()), 1)
        self.assertIsNotNone(self.sistema.buscar_expediente("EXP-2026-0001"))

    def test_cp08_y_h03_fiscalizacion_aprobada_permite_imprimir_licencia(self):
        est = Establecimiento("20123456789", "12345678", "Bodega", "Dir", "Bodega", 40)
        exp = self.sistema.procesar_solicitud(est, acepto_ddjj=True, recibo_pago="REC-0001")
        self.sistema.registrar_resultado_itse(exp.id_expediente, aprobo=True)
        self.assertEqual(exp.estado_tramite, "FINALIZADO_CON_ITSE")
        self.assertTrue(exp.puede_imprimir_licencia())

    def test_cp09_fiscalizacion_desaprobada_revoca_licencia(self):
        est = Establecimiento("20123456789", "12345678", "Bodega", "Dir", "Bodega", 40)
        exp = self.sistema.procesar_solicitud(est, acepto_ddjj=True, recibo_pago="REC-0001")
        self.sistema.registrar_resultado_itse(exp.id_expediente, aprobo=False)
        self.assertEqual(exp.estado_tramite, "LICENCIA_REVOCADA")
        self.assertFalse(exp.puede_imprimir_licencia())

    def test_busqueda_avanzada_y_persistencia(self):
        est1 = Establecimiento("20111111111", "12345678", "Panadería Sol", "Av. Lima 10", "Panadería", 50)
        est2 = Establecimiento("10222222222", "87654321", "Bazar Luna", "Av. Perú 20", "Bazar", 25)
        self.sistema.procesar_solicitud(est1, True, "REC-0010")
        self.sistema.procesar_solicitud(est2, True, "REC-0020")

        res = self.sistema.buscar_avanzado(termino="luna")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].establecimiento.ruc, "10222222222")

        nuevo_sistema = MesaDePartes(self.bitacora, self.repo)
        self.assertEqual(len(nuevo_sistema.listar_todos()), 2)

    def test_control_duplicados_recibo_y_local(self):
        est1 = Establecimiento("20123456789", "12345678", "Bodega A", "Jr. Cusco 456", "Bodega", 40)
        self.sistema.procesar_solicitud(est1, acepto_ddjj=True, recibo_pago="REC-0999")

        # Reutilizar mismo recibo en otro local
        est2 = Establecimiento("20987654321", "87654321", "Bodega B", "Av. Arequipa 120", "Bodega", 50)
        with self.assertRaises(ValidacionError):
            self.sistema.procesar_solicitud(est2, acepto_ddjj=True, recibo_pago="REC-0999")

        # Registrar de nuevo el mismo RUC y dirección con otro recibo
        with self.assertRaises(ValidacionError):
            self.sistema.procesar_solicitud(est1, acepto_ddjj=True, recibo_pago="REC-0888")

    def test_autenticacion_inspector(self):
        self.assertFalse(self.sistema.autenticar_inspector("0000"))
        self.assertTrue(self.sistema.autenticar_inspector("2026"))


if __name__ == "__main__":
    unittest.main(verbosity=2)