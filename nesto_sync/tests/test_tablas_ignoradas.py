"""Tablas que llegan por el topic y que Odoo no procesa: se contestan sin error."""
from odoo.tests.common import TransactionCase

from ..controllers.controllers import NestoSyncController


class TestTablasIgnoradas(TransactionCase):

    def setUp(self):
        super().setUp()
        self.controller = NestoSyncController()

    def test_ofertas_y_prestashop_se_ignoran(self):
        for tabla in ('Ofertas', 'PrestashopProductos'):
            with self.subTest(tabla=tabla):
                self.assertIsNone(self.controller._detect_entity_type({'Tabla': tabla, 'Producto': '123'}))

    def test_las_tablas_de_odoo_se_siguen_procesando(self):
        self.assertEqual(self.controller._detect_entity_type({'Tabla': 'Productos'}), 'producto')
        self.assertEqual(self.controller._detect_entity_type({'Tabla': 'Clientes'}), 'cliente')

    def test_una_tabla_desconocida_sigue_dando_error(self):
        with self.assertRaises(ValueError):
            self.controller._detect_entity_type({'Tabla': 'TablaQueNoExiste'})
