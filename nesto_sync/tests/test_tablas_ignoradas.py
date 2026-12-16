"""Tablas que llegan por el topic y que Odoo no procesa: se contestan sin error."""
import base64
import json

from odoo.tests.common import HttpCase, TransactionCase

from ..controllers.controllers import NestoSyncController

# Mensaje real de una oferta N+M tal como lo publica NestoAPI (NestoAPI#877)
OFERTA_ACTIVA = {
    "Tabla": "Ofertas", "Source": "Nesto", "Usuario": "NUEVAVISION\\Manuel",
    "Empresa": "1", "Tipo": "NM", "Id": 37, "Estado": "activa",
    "FechaDesde": None, "FechaHasta": "2026-12-31T00:00:00", "Audiencia": 1,
    "N": 6, "M": 1, "Productos": ["17404"], "Mezclable": False,
    "AcumulaPrecioEspecial": False, "Nombre": "6+1",
    "FechaModificacion": "2026-12-14T10:15:00",
}
# Al borrar una oferta solo llegan estos campos (sin Productos, N ni M)
OFERTA_RETIRADA = {
    "Tabla": "Ofertas", "Empresa": "1", "Tipo": "NM", "Id": 37,
    "Estado": "retirada", "FechaModificacion": "2026-12-14T10:15:00",
}


class TestTablasIgnoradas(TransactionCase):

    def setUp(self):
        super().setUp()
        self.controller = NestoSyncController()

    def test_ofertas_y_prestashop_se_ignoran(self):
        for tabla in ('Ofertas', 'PrestashopProductos'):
            with self.subTest(tabla=tabla):
                self.assertIsNone(self.controller._detect_entity_type({'Tabla': tabla, 'Producto': '123'}))

    def test_mensajes_reales_de_ofertas_se_ignoran(self):
        for mensaje in (OFERTA_ACTIVA, OFERTA_RETIRADA):
            with self.subTest(estado=mensaje['Estado']):
                self.assertIsNone(self.controller._detect_entity_type(dict(mensaje)))

    def test_las_tablas_de_odoo_se_siguen_procesando(self):
        self.assertEqual(self.controller._detect_entity_type({'Tabla': 'Productos'}), 'producto')
        self.assertEqual(self.controller._detect_entity_type({'Tabla': 'Clientes'}), 'cliente')

    def test_una_tabla_desconocida_sigue_dando_error(self):
        with self.assertRaises(ValueError):
            self.controller._detect_entity_type({'Tabla': 'TablaQueNoExiste'})


class TestOfertasPorElWebhook(HttpCase):
    """El webhook contesta 200 (ACK) a las ofertas: ni reintentos, ni DLQ, ni registros."""

    def _enviar(self, mensaje, message_id):
        sobre = {
            'message': {
                'data': base64.b64encode(json.dumps(mensaje).encode()).decode(),
                'messageId': message_id,
            },
            'subscription': 'test',
        }
        return self.url_open(
            '/nesto_sync', data=json.dumps(sobre),
            headers={'Content-Type': 'application/json'},
        )

    def test_oferta_activa_y_retirada_se_confirman_sin_crear_nada(self):
        Retry = self.env['nesto.sync.message.retry']
        Producto = self.env['product.template'].with_context(active_test=False)
        reintentos, productos = Retry.search_count([]), Producto.search_count([])
        for mensaje in (OFERTA_ACTIVA, OFERTA_RETIRADA):
            with self.subTest(estado=mensaje['Estado']):
                respuesta = self._enviar(mensaje, 'test-oferta-%s' % mensaje['Estado'])
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.text, 'Tabla ignorada')
        self.assertEqual(Retry.search_count([]), reintentos)
        self.assertEqual(Producto.search_count([]), productos)
