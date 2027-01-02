import json
import unittest
from benchmarks.run_full_demo import run
from investigation import verify, digest


class Replay(unittest.TestCase):
    def test_end_to_end(self):
        a = run("a"*40)
        raw = a.export()
        self.assertEqual(raw, run("a"*40).export())
        verify(raw, a.head)
        with self.assertRaises(ValueError):
            verify(raw.replace(b"analytical", b"counterfeit"), a.head)
        events = {e["id"]: e["data"]["results"] for e in json.loads(raw)["events"]}
        for key in ("analytical", "shot-read"):
            result = events[key]
            for comp in result["comparisons"]:
                self.assertEqual(digest(comp["plan"]), comp["pin"])
                self.assertTrue(comp["final"]["may_conclude"])
            self.assertEqual(result["guard"][0]["execution"], "withheld")
            self.assertEqual(result["probe"]["status"], "ok")
            self.assertEqual(result["detector"]["diagnosis"]["estimate"], 1.)
        self.assertEqual(events["controls"]["rejected"]["outcome"], "all rejected")
