import unittest
from dataclasses import replace
import numpy as np
from models import ApparatusConfig, DetectorModel, Protocol, intensity, PhysicalHypothesis
from backends.fast_analytical import Analytical, Design, profile
from backends.realistic_bench import Realistic, Fault


class Propagation(unittest.TestCase):
    def setUp(self):
        self.b = Design(ApparatusConfig(532, 2500, 200, 40, 1000),
                        DetectorModel(50, .8, 1, 10, 2, 10000, 14), Protocol(.01))

    def test_reference(self):
        x = np.linspace(-50000, 50000, 101)
        for n in (1, 2, 3):
            a = replace(self.b.bench, slits=n, distance_mm=3900)
            b = replace(self.b, bench=a)
            np.testing.assert_allclose(profile(b, x, .45),
                                       [intensity(PhysicalHypothesis(visibility=.45), a, t)
                                        for t in x], atol=1e-12)
            self.assertAlmostEqual(profile(b, 0., 1.), 1)
        near = replace(self.b, propagation="fresnel")
        np.testing.assert_allclose(profile(near, x, 1., 128), profile(near, x, 1., 256), atol=2e-5)
        far = replace(self.b, bench=replace(self.b.bench, distance_mm=200000))
        np.testing.assert_allclose(profile(far, x, 1.),
                                   profile(replace(far, propagation="fresnel"), x, 1.), atol=1e-6)

    def test_sensor(self):
        x = [0, 500, 900]
        clean = Analytical().predict(self.b, x)
        np.testing.assert_equal(Realistic(noise=False).observe(self.b, x, 1, 1), clean)
        noisy = Realistic(Fault(dark_e_s=10000, drift_ppm=5))
        np.testing.assert_equal(noisy.observe(self.b, x, 1, 2), noisy.observe(self.b, x, 1, 2))
        draws = np.array([noisy.observe(self.b, [0], 1, seed)[0] for seed in range(1500)])
        self.assertLess(abs(draws.mean()-500), 2)
        self.assertLess(abs(draws.var()-504), 65)
