import unittest
from agents.manifest import CAPABILITIES
from agents.search import BOUNDS, evaluate, search


def flat(spec, manifest):
    return dict(bits=1., selected=[0])


class Search(unittest.TestCase):
    def test_equal_budgets_and_every_candidate_logged(self):
        for strategy in ("hybrid", "grid", "random"):
            r = search(4, 40, flat, strategy, start=CAPABILITIES["reference"])
            self.assertEqual(r, search(4, 40, flat, strategy, start=CAPABILITIES["reference"]))
            rows = r["evaluations"]
            self.assertEqual(len(rows), 40)
            self.assertTrue(all(x["physical_authority"] is False for x in rows))
            self.assertGreater(len({x["specification"]["slits"] for x in rows}), 1)
            for key in BOUNDS:
                self.assertGreater(len({x["specification"][key] for x in rows}), 1)
            for x in rows:
                if x["status"] != "eligible":
                    self.assertIn("reason", x)

    def test_guard_is_authoritative(self):
        spec = dict(CAPABILITIES["reference"], separation_um=640., distance_mm=460.)
        row = evaluate(spec, flat)
        self.assertNotEqual(row["status"], "eligible")
        self.assertIn("far_field", row["reason"])
        self.assertEqual(row["execution"], "withheld")
        self.assertEqual(evaluate(dict(spec, mode="unknown"), flat)["status"], "invalid")
