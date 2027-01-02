"""Adversarial fixtures: every objection must follow from evidence, not flags."""
import unittest
import numpy as np
from agents.manifest import CAPABILITIES, check, compile_manifest, design_of
from agents.inference import Fit
from agents.search import candidate_positions
from agents.socratic_critic import audit_conclusion, audit_design
from agents.theories import Named

REF = CAPABILITIES["reference"]
POINT, FINITE = Named("point", "jones", False, False), Named("finite", "jones", True, False)


def context(rivals, positions, spec=REF, amplitude=1., **extra):
    m = compile_manifest(spec, positions)
    d = design_of(m)
    fits = [Fit(t, []) for t in rivals]
    for f in fits:
        f.amplitude = amplitude  # as if the data had shown a brighter source
    x = np.asarray(m["specification"]["positions_um"], float)
    dense_x = np.asarray(candidate_positions(spec), float)
    mu, sd = map(np.array, zip(*[f.predict(d, x) for f in fits]))
    dm, ds = map(np.array, zip(*[f.predict(d, dense_x) for f in fits]))
    c = dict(verdict=check(m), fresnel=d.bench.fresnel_number, names=[t.name for t in rivals],
             prior=np.full(len(rivals), 1/len(rivals)), mu=mu, sd=sd, dense_mu=dm, dense_sd=ds,
             dense_x=dense_x, selected_x=x, searched=np.full((len(rivals),)*2, 1e9),
             dark_frames=True, dark_sd_adu=0., binning_max=1., binning_sensitivity=0.)
    c.update(extra)
    return c


def kinds(objections):
    return {o["assumption"] for o in objections}


class Critic(unittest.TestCase):
    def test_omitted_envelope_is_found_at_wide_angles(self):
        central = np.linspace(-1500, 1500, 12)
        found = audit_design(context([POINT, FINITE], central))
        self.assertIn("untested-rival", kinds(found))
        self.assertIn("wide angles", next(o for o in found
                                          if o["assumption"] == "untested-rival")["rationale"])
        wide = candidate_positions(REF)[::5]
        self.assertNotIn("untested-rival", kinds(audit_design(context([POINT, FINITE], wide))))

    def test_aliasing_design_is_blocked(self):
        spec = dict(REF, slit_um=20., separation_um=100., wavelength_nm=450., distance_mm=600.,
                    mode="bulk")
        found = audit_design(context([FINITE], candidate_positions(spec)[::6], spec))
        block = [o for o in found if o["severity"] == "block"]
        self.assertTrue(block and "sampling" in block[0]["rationale"])

    def test_confounded_coherence_requires_calibration(self):
        c = context([FINITE, Named("v", "jones", True, True)], candidate_positions(REF)[::5],
                    dark_frames=False, dark_sd_adu=100.)
        self.assertIn("dark-calibration", kinds(audit_design(c)))
        c = dict(c, dark_frames=True, binning_max=.6, binning_sensitivity=.3)
        self.assertIn("pixel-response", kinds(audit_design(c)))

    def test_unidentifiable_rivals(self):
        c = context([FINITE, Named("photon", "photon", True, False)], candidate_positions(REF)[::5],
                    searched=np.zeros((2, 2)))
        self.assertIn("identifiability", kinds(audit_design(c)))

    def test_accepts_a_justified_experiment(self):
        c = context([Named("b", "ballistic", False, False), FINITE], candidate_positions(REF)[::4])
        self.assertEqual(audit_design(c), [])

    def test_saturation_and_adequacy(self):
        spec = dict(REF, power=149., exposure_s=.025, mode="coarse")
        c = context([FINITE], [0, 2000, 5000], spec, amplitude=5.)
        self.assertIn("saturation", kinds(audit_design(c)))
        self.assertIn("adequacy", kinds(audit_conclusion(dict(adequate=False, max_z=9., censored=0))))
