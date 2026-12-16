"""La foto del producto no se descarga ni se reescribe si no ha cambiado.

Hasta la 2.12.1 cada mensaje de Productos descargaba la foto de la tienda y la
escribía de nuevo: la comprobación de la URL no encontraba el producto y la
imagen descargada (texto) nunca era igual a la guardada (bytes).
"""
import base64
from io import BytesIO
from unittest.mock import MagicMock, patch

from PIL import Image

from odoo.tests.common import TransactionCase

from ..core.entity_registry import EntityRegistry
from ..transformers.field_transformers import FieldTransformerRegistry

TIENDA = 'https://www.productosdeesteticaypeluqueriaprofesional.com'
URL = f'{TIENDA}/95013-home_default/producto-de-prueba.jpg'


def _png(color):
    salida = BytesIO()
    Image.new('RGB', (4, 4), color).save(salida, 'PNG')
    return salida.getvalue()


class TestImagenSinCambios(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.png = _png('red')
        cls.producto = cls.env['product.template'].with_context(skip_sync=True).create({
            'name': 'Producto con foto', 'producto_externo': 'T9001', 'default_code': 'T9001',
            'url_imagen_actual': URL, 'image_1920': base64.b64encode(cls.png)})
        cls.transformador = FieldTransformerRegistry.get('url_to_image')
        cls.servicio = EntityRegistry().get_service('producto', cls.env)

    def _transformar(self, url, referencia='T9001', contenido=None):
        respuesta = MagicMock()
        respuesta.headers = {'Content-Type': 'image/png'}
        respuesta.content = contenido or self.png
        with patch('requests.get', return_value=respuesta) as descarga:
            valores = self.transformador.transform(
                url, {'env': self.env, 'message': {'Producto': referencia, 'Tabla': 'Productos'}})
        return valores, descarga

    def test_misma_url_no_descarga_ni_toca(self):
        valores, descarga = self._transformar(URL)
        self.assertEqual(valores, {})
        descarga.assert_not_called()

    def test_producto_archivado_tampoco_descarga(self):
        self.producto.with_context(skip_sync=True).active = False
        valores, descarga = self._transformar(URL)
        self.assertEqual(valores, {})
        descarga.assert_not_called()

    def test_url_nueva_si_descarga(self):
        nueva = f'{TIENDA}/95099-home_default/producto-de-prueba.jpg'
        valores, descarga = self._transformar(nueva, contenido=_png('blue'))
        descarga.assert_called_once()
        self.assertEqual(valores['url_imagen_actual'], nueva)
        self.assertTrue(valores['image_1920'])

    def test_misma_url_sin_imagen_guardada_reintenta(self):
        self.producto.with_context(skip_sync=True).image_1920 = False
        valores, descarga = self._transformar(URL)
        descarga.assert_called_once()
        self.assertTrue(valores['image_1920'])

    def test_producto_nuevo_descarga(self):
        valores, descarga = self._transformar(URL, referencia='T9002')
        descarga.assert_called_once()
        self.assertTrue(valores['image_1920'])

    def test_la_misma_imagen_no_es_un_cambio(self):
        guardada = self.producto.image_1920
        self.assertIsInstance(guardada, bytes)
        distinto = self.servicio._values_are_different
        self.assertFalse(distinto('image_1920', guardada, guardada.decode(), self.producto))
        self.assertTrue(distinto('image_1920', guardada, base64.b64encode(_png('blue')).decode(), self.producto))
        self.assertTrue(distinto('image_1920', guardada, None, self.producto), 'Quitar la foto sí es un cambio')
        self.assertFalse(distinto('image_1920', False, None, self.producto), 'Sin foto antes y después')
