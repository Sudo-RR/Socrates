import json
import math
import unittest
from pathlib import Path
from sweep import sweep

spec = dict(format="lab.sweep/1", project=json.loads(Path("../sim/examples/rc.json").read_text()),
            node="source", parameter="V", probe="filter", values=[6, 4, 5],
            target=3.16, tolerance=.01)


def analytic(p):
    v = p["nodes"]["source"]["parameters"]["V"]
    y = v * (1 - math.exp(-p["dt_s"] * p["steps"]))
    return dict(samples={"filter": [y]}, bindings={"filter": {"output": "V"}})


class Study(unittest.TestCase):
    def test_ranking(self):
        result = sweep(spec, analytic)
        self.assertEqual(result["best"]["value"], 5)
        self.assertTrue(result["best"]["accepted"])
        self.assertEqual(result["best"]["step_delta"], 0)
        self.assertAlmostEqual(result["best"]["secant"], 1-math.exp(-1))
        self.assertEqual(spec["project"]["nodes"]["source"]["parameters"]["V"], 5)

    def test_bisection(self):
        study = dict(spec, method="bisect", values=[4, 6], target=3.3, tolerance=.001)
        result = sweep(study, analytic)
        self.assertEqual(result["sequence"][:4], [4, 6, 5, 5.5])
        self.assertEqual(result["stop"], "target reached")
        self.assertEqual(sweep(dict(study, target=10), analytic)["stop"], "target not bracketed")
        self.assertEqual(sweep(dict(study, tolerance=0), analytic)["stop"], "evaluation limit")
        with self.assertRaises(ValueError):
            sweep(dict(spec, method="bisect"), analytic)

    def test_invalid(self):
        for values in ([1], [1, 1], [0, False], [1, math.inf], list(range(17))):
            with self.assertRaises(ValueError):
                sweep(dict(spec, values=values), analytic)


if __name__ == "__main__":
    unittest.main()
