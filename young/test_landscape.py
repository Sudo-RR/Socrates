import unittest
from dataclasses import replace

from landscape import Profile, Setup, assess, campaign, pixels, report, signal


class Landscape(unittest.TestCase):
    def test_independent_labels(self):
        data = campaign(42, 0)
        rows = data["candidates"]
        # Fixed labels from the rail, offset, pitch conversion and calibration contracts.
        failures = {6: "travel", 9: "offset", 11: "units", 12: "calibration"}
        self.assertEqual(len(rows), 13)
        for row in rows:
            i = row["id"]
            status = "inadmissible" if i in failures else "unresolved" if i == 10 else "admissible"
            self.assertEqual(row["decision"]["status"], status)
            if i in failures:
                self.assertIn(failures[i], row["decision"]["reasons"])
            self.assertEqual(row["prediction"] is None, status != "admissible")
        self.assertEqual(report(data).count("<polyline"), 8)
        self.assertEqual(len({tuple(r["prediction"]) for r in rows[:4]}), 4)
        self.assertTrue(all(r["setup"] == rows[0]["setup"] for r in rows[:4]))

    def test_replay_and_limits(self):
        self.assertEqual(campaign(7, 3), campaign(7, 3))
        for offset, ok in [(-501, False), (-500, True), (500, True), (501, False)]:
            p = replace(Profile(), offset_um=offset)
            self.assertEqual(assess(Setup(), p).status == "admissible", ok)

    def test_analytic_controls(self):
        s = Setup()
        self.assertEqual(signal(s, Profile(0), 0), .5)
        self.assertEqual(signal(s, Profile(), 0), 1)
        self.assertAlmostEqual(signal(s, Profile(), 532 * 990 / (2 * 248)), 0)
        y = list(pixels(s, Profile()))
        self.assertEqual(len(y), 600)
        self.assertEqual(y, y[::-1])
        self.assertTrue(all(0 <= x <= 1 for x in y))
