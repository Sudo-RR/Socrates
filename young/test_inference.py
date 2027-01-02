import unittest
import numpy as np
from agents.inference import Batch, Fit, compare, greedy_information, _log_phi
from agents.manifest import CAPABILITIES, compile_manifest, design_of
from agents.theories import Named
from backends.fast_analytical import parts

REF = CAPABILITIES["reference"]


def observe(v, x, rng, dark=0., binning=1):
    m = compile_manifest(REF, x)
    d = design_of(m, binning=binning)
    n = d.sensor.integration_samples
    s = np.asarray(m["specification"]["positions_um"], float)[:, None] + \
        ((np.arange(n)+.5)/n-.5)*d.sensor.pitch_um
    c, i = parts(d, s)
    e = d.protocol.exposure_s*((v*c+(1-v)*i).mean(1)*d.bench.photons_per_um_s*d.sensor.pitch_um*.8
                               + 10 + dark)
    return Batch(m, np.rint(rng.poisson(e) + rng.normal(0, 2, e.shape)))


class Inference(unittest.TestCase):
    def test_information_properties(self):
        rng = np.random.default_rng(0)
        mu = np.array([[10., 50.], [10., 90.]])
        sd = np.ones_like(mu)
        chosen, bits = greedy_information(mu, sd, [.5, .5], 1, rng)
        self.assertEqual(chosen, [1])
        self.assertAlmostEqual(bits, 1, delta=.02)
        _, zero = greedy_information(np.ones((2, 3)), np.ones((2, 3)), [.5, .5], 3, rng)
        self.assertLess(abs(zero), .02)
        _, skew = greedy_information(mu, sd, [.9, .1], 1, rng)
        self.assertLess(skew, 1)  # bounded by the prior entropy, 0.47 bits
        self.assertGreater(skew, .4)

    def test_partial_visibility_recovered_off_grid(self):
        rng = np.random.default_rng(1)
        x = np.linspace(-9000, 9000, 48)
        data = [observe(.437, x, rng)]
        fits, post = compare([Named("c", "jones", True, False), Named("p", "jones", True, True),
                              Named("b", "ballistic", False, False)], data)
        self.assertAlmostEqual(post.sum(), 1)
        self.assertEqual(int(np.argmax(post)), 1)
        lo, hi = fits[1].interval()
        self.assertTrue(lo - .025 <= .437 <= hi + .025)
        self.assertTrue(fits[1].adequate)
        self.assertFalse(fits[2].adequate)

    def test_dark_frame_constrains_offset(self):
        rng = np.random.default_rng(2)
        m = compile_manifest(REF, np.linspace(-1000, 1000, 16), shutter="closed")
        e = .01*(10+5000)
        dark = Batch(m, np.rint(rng.poisson(e, 16) + rng.normal(0, 2, 16)))
        f = Fit(Named("p", "jones", True, True), [dark, observe(.8, np.linspace(-9000, 9000, 32),
                                                                 rng, dark=5000.)])
        self.assertLess(abs(f.dark-5000), 4*f.dark_sd)

    def test_underflow_and_no_data(self):
        self.assertTrue(np.isfinite(_log_phi(np.array([-60., 0., 60.]))).all())
        f = Fit(Named("p", "jones", True, True), [])
        self.assertTrue(f.supported)
        self.assertAlmostEqual(sum(f.binning_posterior.values()), 1)


class JournalPosterior(unittest.TestCase):
    def test_posterior_record_is_always_valid(self):
        from types import SimpleNamespace
        from agents.scientist import Scientist
        from investigation import Posterior, validate
        rng = np.random.default_rng(0)
        for _ in range(500):
            k = int(rng.integers(1, 12))
            post = rng.dirichlet(np.full(k, .05))
            post[rng.random(k) < .3] = 0.
            post[rng.random(k) < .1] = 1e-300
            names = [f"t{int(i)}" for i in rng.integers(0, 6, k)]
            fake = SimpleNamespace(population=[SimpleNamespace(formula=n) for n in names])
            validate(Posterior(Scientist._posterior(fake, post)))


class Censoring(unittest.TestCase):
    def test_saturated_pixels_carry_information(self):
        from agents.inference import ceiling
        rng = np.random.default_rng(4)
        x = np.linspace(-9000, 9000, 48)
        bright = dict(REF, power=149., exposure_s=.025, mode="coarse")
        m = compile_manifest(bright, x)
        d = design_of(m)
        n = d.sensor.integration_samples
        s = np.asarray(m["specification"]["positions_um"], float)[:, None] + \
            ((np.arange(n)+.5)/n-.5)*d.sensor.pitch_um
        c, i = parts(d, s)
        e = 5*d.protocol.exposure_s*((.6*c+.4*i).mean(1)*d.bench.photons_per_um_s*200*.8) + .25
        y = np.minimum(np.rint(rng.poisson(e) + rng.normal(0, 2, e.shape)), ceiling())
        batch = Batch(m, y)
        self.assertGreater((~batch.keep).sum(), 0)
        partial, coherent = Named("p", "jones", True, True), Named("c", "jones", True, False)
        fits, post = compare([partial, coherent, Named("b", "ballistic", False, False)], [batch])
        self.assertEqual(int(np.argmax(post)), 0)
        self.assertTrue(fits[0].adequate)
        self.assertGreater(fits[0].censored, 0)
        # A censored pixel counts against a fit that predicts it dim.
        dim = Fit(Named("b", "ballistic", False, False), [batch])
        self.assertFalse(dim.adequate)
        # Compared with discarding the clipped pixels, censoring adds evidence against
        # the rival that predicts them dim.
        kept = batch.keep.copy()
        m2 = dict(m, specification=dict(m["specification"], positions_um=[
            int(v) for v, k in zip(batch.x, kept) if k]), orchestration=dict(
            batch=int(kept.sum()), order="as listed"))
        dropped = Batch(m2, y[kept])
        lbf = lambda data: Fit(partial, data).log_evidence - Fit(Named("b", "ballistic", False, False), data).log_evidence  # noqa: E731
        self.assertGreater(lbf([batch]), lbf([dropped]))
