import shutil
import unittest
from discovery import discover, proposals, study


@unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
class Discovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = discover()

    def test_observations(self):
        a, b, fault = self.data["studies"]
        self.assertNotEqual(a["steps"][0]["counts"], b["steps"][0]["counts"])
        self.assertEqual([s["outcome"] for s in (a, b, fault)],
                         ["Coherent", "No fringes", "All rejected"])
        self.assertEqual(fault["steps"][0]["weights"], {})

    def test_no_source_leakage_and_budget(self):
        initial = self.data["studies"][0]["steps"][0]
        for run in self.data["studies"]:
            self.assertEqual(initial["gains"], run["steps"][0]["gains"])
            self.assertEqual(360-run["remaining"], 120*len(run["steps"]))
            seen = set()
            for s in run["steps"]:
                self.assertEqual(s["choice"], int(max(s["gains"], key=s["gains"].get)))
                self.assertNotIn(s["choice"], seen)
                seen.add(s["choice"])
                self.assertEqual(sum(s["counts"]), 120)

    def test_no_forced_winner(self):
        self.assertEqual(study([], "coherent", 42)["outcome"], "Inconclusive")
        only = [self.data["pool"][7]]
        self.assertEqual(study(only, "coherent", 42)["outcome"], "Inconclusive")

    def test_grid(self):
        self.assertEqual(sum(not p["exclusion"] for p in self.data["pool"]), 9)
        for field in ([True], [1, 1], [], [1]*9):
            with self.assertRaises(ValueError):
                proposals(self.data["proposals"] | dict(wave_nm=field))
