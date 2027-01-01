from dataclasses import replace
import math
import unittest

from investigation import Journal, verify
import models as m


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.a = m.ApparatusConfig(532, 2000, 200, 40, 1000)
        self.h = m.PhysicalHypothesis()
        self.d = m.DetectorModel(50, .8, 1, 10, 2, 10000, 12)
        self.p = m.Protocol(.01)

    def test_detector_only(self):
        before = m.intensity(self.h, self.a, 0)
        normal = m.observe(self.h, self.a, self.d, self.p, 0)
        clipped = replace(self.d, saturation_e=50)
        self.assertGreater(normal.values[0], 50)
        self.assertEqual(m.observe(self.h, self.a, clipped, self.p, 0).values, [50])
        self.assertEqual(m.intensity(self.h, self.a, 0), before)
        self.assertEqual(m.intensity(replace(self.h, visibility=0), self.a, 0), .5)
        self.assertEqual(self.d.saturation_e, 10000)

    def test_sampling(self):
        coarse = replace(self.d, pitch_um=1200)
        with self.assertRaisesRegex(ValueError, "undersampled"):
            m.observe(self.h, self.a, coarse, self.p, 0)
        obs = m.observe(self.h, self.a, coarse, replace(self.p, diagnostic=True), 0)
        self.assertIn("diagnostic", obs.source)

    def test_domain(self):
        for patch in (dict(slit_um=200), dict(distance_mm=-1), dict(wavelength_nm=math.nan)):
            with self.assertRaises(ValueError):
                replace(self.a, **patch)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            m.observe(self.h, replace(self.a, distance_mm=200), self.d, self.p, 0)
        with self.assertRaises(ValueError):
            m.LiveState(aligned=1)

    def test_likelihood(self):
        self.assertAlmostEqual(sum(math.exp(m.log_likelihood(i, 3)) for i in range(50)), 1)
        self.assertEqual(m.log_likelihood(1, 0), -math.inf)
        self.assertEqual(m.log_likelihood(0, 0), 0)

    def test_trace(self):
        log = Journal("a"*40, 1, {"models": "1"})
        m.record_design(log, self.h, self.a, self.d, self.p, m.CalibrationPrior(-1, 1), m.LiveState())
        log.append("pixel", m.observe(self.h, self.a, self.d, self.p, 0), ["protocol"])
        self.assertTrue(verify(log.export(), log.head).current("pixel"))
        self.assertIn(b'"aligned":null', log.export())
