import unittest
import numpy as np
from agents.theory_generator import Expression, evolve
from models import ApparatusConfig


class Evolution(unittest.TestCase):
    def test_mutation(self):
        initial = [Expression(False, 0, 0.), Expression(False, 1, 1.)]
        for wavelength in (430, 620):
            a = ApparatusConfig(wavelength, 2700, 180, 42, 10)
            def predict(m):
                return m.evaluate(a, np.linspace(-45000, 45000, 91))
            for v in (.35, .75, 1.):
                target = Expression(True, 1, v)
                y = predict(target)
                hist = evolve(initial, predict, y, .001, 5)
                self.assertEqual(hist, evolve(initial[::-1], predict, y, .001, 5))
                last = hist[-1]
                self.assertEqual(last["formulas"][last["evidence"]["winner"]], target.formula)
            bad = evolve(initial, predict, np.full(91, 2.), .01, 3)
            self.assertEqual(bad[-1]["evidence"]["outcome"], "all rejected")
        with self.assertRaises(ValueError):
            Expression(True, 4, 1.)
