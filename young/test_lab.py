from itertools import product
import unittest
from lab import check, sample, unique, FIELDS, json, Path

CASES = Path(__file__).parent/'cases'


def load(name):
    return json.loads((CASES/(name+'.json')).read_text(), object_pairs_hook=unique)


class Lab(unittest.TestCase):
    def test_cases(self):
        for name, pair in [('near',(False,True)), ('edge',(False,True)),
                           ('ready',(True,True)), ('far',(True,False))]:
            s = load(name)
            v = check(s)
            self.assertEqual((v['sampling'], v['coverage']), pair)
            if not all(pair):
                with self.assertRaises(ValueError):
                    sample(s, 0)

    def test_all_corners(self):
        for name in ('near','edge','ready','far'):
            s = load(name)
            corners = list(product(*(s[k] for k in FIELDS)))
            self.assertEqual(check(s)['sampling'],
                             all(w*l >= 4*p*d for w,l,d,p,b in corners))
            self.assertEqual(check(s)['coverage'],
                             all(5*w*l <= b*d for w,l,d,p,b in corners))

    def test_inclusive(self):
        s = dict(load('ready'), wave_nm=[500]*2, distance_mm=[200]*2,
                 separation_um=[250]*2, pitch_um=[100]*2, width_um=[2000]*2)
        self.assertTrue(check(s)['sampling'] and check(s)['coverage'])

    def test_invalid(self):
        for bad in ([0,1],[2,1],[1,1000001],[True,2],[1.0,2],[1]):
            with self.assertRaises(ValueError):
                check(dict(load('ready'),wave_nm=bad))
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}',object_pairs_hook=unique)

    def test_replay(self):
        s = load('ready')
        bins = sample(s,42)
        self.assertEqual(sum(bins),10000)
        self.assertEqual(len(bins),300)
        self.assertEqual(bins,sample(s,42))
        self.assertGreater(sum(bins[148:152]), 5*sum(bins[159:163]))
