import math
import unittest
from dataclasses import replace
from models import ApparatusConfig, PhysicalHypothesis, intensity


class Limits(unittest.TestCase):
    def test_profiles(self):
        a = ApparatusConfig(500, 2000, 200, 40, 10)
        for x in (0, 2500, 5000, 25000, -1700):
            k = math.pi*x/1e6
            env = (math.sin(40*k)/(40*k) if x else 1)**2
            for v in (0, .45, 1):
                h = PhysicalHypothesis(visibility=v)
                self.assertAlmostEqual(intensity(h, a, x), env*(1+v*math.cos(400*k))/2)
                self.assertAlmostEqual(intensity(h, replace(a, slits=1), x), env)
                self.assertAlmostEqual(intensity(h, a, x), intensity(h, a, -x))
            self.assertAlmostEqual(intensity(h, replace(a, slit_um=.0001), x), math.cos(200*k)**2)
