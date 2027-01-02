import unittest
from agents.search import evaluate, search, BOUNDS


class Search(unittest.TestCase):
    def test_budget(self):
        for method in ("hybrid", "grid", "random"):
            result = search(42, 48, method)
            self.assertEqual(result, search(42, 48, method))
            rows = result["evaluations"]
            self.assertEqual(len(rows), 48)
            self.assertEqual({r["specification"]["slits"] for r in rows}, {1, 2, 3})
            for key in BOUNDS:
                self.assertGreater(len({r["specification"][key] for r in rows}), 1)
            self.assertTrue(all(r["physical_authority"] is False for r in rows))
            spec = result["best"]["specification"]
            self.assertEqual(evaluate(dict(spec, slit_um=0))["execution"], "withheld")
            self.assertEqual(evaluate(dict(spec, mode="unknown"))["status"], "unsupported")
            bad = dict(spec, mode="coarse", wavelength_nm=405, distance_mm=450,
                       separation_um=650, slits=3)
            self.assertEqual(evaluate(bad)["reason"], "undersampled")
