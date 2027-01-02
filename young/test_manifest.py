import unittest
from agents.manifest import CAPABILITIES, check, compile_manifest, design_of, nominal_snapshot
from agents.search import candidate_positions

REF = CAPABILITIES["reference"]


class Manifest(unittest.TestCase):
    def test_reference_is_covered_by_reviewed_compiler(self):
        v = check(compile_manifest(REF, candidate_positions(REF)))
        self.assertTrue(v["admitted"], v)
        self.assertEqual(v["verified_compiler"], "accepted")

    def test_rejections_are_deterministic_and_named(self):
        cases = [(dict(separation_um=40.), "geometry"), (dict(distance_mm=450., separation_um=400.),
                 "far_field"), (dict(tag=30), "structure: unsupported tag_deg"),
                (dict(slits=1, tag=90), "polarisation")]
        for patch, reason in cases:
            spec = dict(REF, **patch)
            m = compile_manifest(spec, candidate_positions(spec))
            self.assertEqual(check(m), check(m))
            self.assertIn(reason, check(m)["reasons"], patch)
        m = compile_manifest(REF, [60000])
        self.assertIn("window", check(m)["reasons"])

    def test_extension_is_labelled_unverified(self):
        spec = dict(REF, tag=90, analyser=45)
        v = check(compile_manifest(spec, candidate_positions(spec)))
        self.assertTrue(v["admitted"])
        self.assertEqual(v["verified_compiler"], "not covered")

    def test_execution_guard_and_budget(self):
        m = compile_manifest(dict(REF, power=400., exposure_s=.025), [0])  # beyond catalogue
        self.assertTrue(any(r.startswith("execution-guard") for r in check(m)["reasons"]))
        m = compile_manifest(REF, [0, 10])
        snap = dict(nominal_snapshot(m), spent=CAPABILITIES["budget_positions"]-1)
        self.assertIn("batch-budget", check(m, snap)["reasons"])
        self.assertFalse(check(m, dict(snap, interlock=0, spent=0))["admitted"])

    def test_non_integer_fields_fail_closed(self):
        m = compile_manifest(REF, [0])
        m["specification"]["slit_um"] = 40.5
        self.assertFalse(check(m)["admitted"])

    def test_apparatus_rebuilt_from_integers(self):
        d = design_of(compile_manifest(dict(REF, wavelength_nm=532.4), [0]), binning=2)
        self.assertEqual(d.bench.wavelength_nm, 532.)
        self.assertEqual(d.sensor.pitch_um, 200.)
