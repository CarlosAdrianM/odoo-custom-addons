"""Formas de escribir la unidad que llegan de Nesto y antes no se reconocían."""
from odoo.tests.common import TransactionCase

from ..transformers.unidad_medida_transformer import (
    UnidadMedidaConfig,
    transform_unidad_medida_y_tamanno,
)


class TestUnidadesMedidaAlias(TransactionCase):

    def test_variantes_con_punto_y_alias(self):
        casos = {
            'ml.': ('volume', 0.000001), 'ML.': ('volume', 0.000001),
            'cc': ('volume', 0.000001),
            'gr.': ('weight', 0.001), 'g.': ('weight', 0.001), 'grs': ('weight', 0.001),
            ' Kg. ': ('weight', 1),
        }
        for unidad, esperado in casos.items():
            with self.subTest(unidad=unidad):
                self.assertEqual(UnidadMedidaConfig.get_unit_type(unidad), esperado)

    def test_las_de_siempre_no_cambian(self):
        self.assertEqual(UnidadMedidaConfig.get_unit_type('ml'), ('volume', 0.000001))
        self.assertEqual(UnidadMedidaConfig.get_unit_type('kg'), ('weight', 1))
        self.assertEqual(UnidadMedidaConfig.get_unit_type('m'), ('length', 1))
        self.assertEqual(UnidadMedidaConfig.get_unit_type(''), (None, None))

    def test_ml_con_punto_rellena_el_volumen(self):
        resultado = transform_unidad_medida_y_tamanno(self.env, {'Tamanno': 250, 'UnidadMedida': 'ml.'})
        self.assertAlmostEqual(resultado['volume_ml'], 250)

    def test_gramos_con_punto_rellenan_el_peso(self):
        resultado = transform_unidad_medida_y_tamanno(self.env, {'Tamanno': 500, 'UnidadMedida': 'gr.'})
        self.assertAlmostEqual(resultado['weight'], 0.5)

    def test_unidades_de_conteo_no_mapean_ni_avisan(self):
        logger = 'odoo.addons.nesto_sync.transformers.unidad_medida_transformer'
        for unidad in ('und', 'und.', 'UND', 'un', 'unid', 'unids', 'Unids', 'unds', 'pares', 'PAR', 'par'):
            with self.subTest(unidad=unidad):
                with self.assertNoLogs(logger, level='WARNING'):
                    self.assertEqual(
                        transform_unidad_medida_y_tamanno(self.env, {'Tamanno': 1, 'UnidadMedida': unidad}), {})

    def test_una_unidad_rara_sigue_avisando(self):
        logger = 'odoo.addons.nesto_sync.transformers.unidad_medida_transformer'
        with self.assertLogs(logger, level='WARNING'):
            self.assertEqual(transform_unidad_medida_y_tamanno(self.env, {'Tamanno': 50, 'UnidadMedida': 'Hz'}), {})
