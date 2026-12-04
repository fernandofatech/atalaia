import csv
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'coletor'))
import sondagem  # noqa: E402


def voo(nome):
    return [dict(r, datetime=r['timestamp']) for r in csv.DictReader((RAIZ / 'tests/dados' / nome).open())]


class Sondagem(unittest.TestCase):
    def test_orvalho(self):
        self.assertAlmostEqual(sondagem.orvalho(25.0, 100.0), 25.0, places=3)
        self.assertAlmostEqual(sondagem.orvalho(30.0, 50.0), 18.4, delta=0.3)

    def test_perfil_so_subida(self):
        cam = sondagem.perfil(voo('exemplo_rs41.csv'))
        self.assertGreater(len(cam), 200)
        alts = [c['alt'] for c in cam]
        self.assertEqual(alts, sorted(alts))
        self.assertTrue(all(c['p'] > 0 for c in cam))
        # pressão cai com a altura
        self.assertGreater(cam[0]['p'], cam[-1]['p'])

    def test_indices_dia_estavel(self):
        cam = sondagem.perfil(voo('exemplo_rs41.csv'))
        r = sondagem.indices(cam)
        self.assertIn('tropopausa_m', r)
        self.assertTrue(14000 < r['tropopausa_m'] < 18000)
        self.assertTrue(4000 < r['isoterma_0_m'] < 6000)
        self.assertEqual(sondagem.interpreta(r)['nivel'], 'baixo')

    def test_superficie_completa_parcela(self):
        cam = sondagem.perfil(voo('exemplo_rs41_noite.csv'))
        r = sondagem.indices(cam, superficie=dict(t=24.0, td=19.0, p=930.0, alt=722))
        self.assertEqual(r['parcela_de'], 'superficie_modelo')
        self.assertIn('cape', r)
        self.assertIn('lifted_index', r)


if __name__ == '__main__':
    unittest.main()
