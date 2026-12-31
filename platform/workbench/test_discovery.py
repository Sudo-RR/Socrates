import unittest
from discovery import discover, predict, HOLDOUT, POOL
from mirror_benchmark import predict as reference

DEFAULT = dict(seed=0,budget=10,sigma=.02)


def sensor(v):
    return reference(1,v)["fraction"]


class Discovery(unittest.TestCase):
    def test_adaptive(self):
        report = discover(DEFAULT, sensor)
        self.assertEqual(report, discover(DEFAULT, sensor))
        self.assertEqual(report["leader"],"quadratic")
        self.assertEqual(report["verdict"],"supported")
        remaining = set(POOL)
        for row in report["history"]:
            self.assertEqual({c["volts"] for c in row["candidates"]},remaining)
            self.assertEqual(row["volts"],max(row["candidates"],key=lambda c:c["variance"])["volts"])
            self.assertAlmostEqual(sum(row["posterior"].values()),1)
            remaining.remove(row["volts"])
        other = discover(dict(DEFAULT,seed=2),sensor)
        self.assertNotEqual(other["history"][1]["volts"],report["history"][1]["volts"])

    def test_alternative_laws(self):
        for e,name in enumerate(["stationary","linear","quadratic","cubic"]):
            model = dict(exponent=e,nm_at_6V=450 if e else 0)
            report = discover(DEFAULT,lambda v:predict(model,v))
            self.assertEqual(report["leader"],name)
            self.assertEqual(report["verdict"],"supported")

    def test_holdout_never_used_for_training(self):
        clean = discover(DEFAULT,sensor)
        bad = discover(DEFAULT,lambda v:1-sensor(v) if v in HOLDOUT else sensor(v))
        self.assertEqual(clean["history"],bad["history"])
        self.assertEqual(clean["models"],bad["models"])
        self.assertEqual(bad["verdict"],"holdout failed")

    def test_limits(self):
        short = discover(dict(DEFAULT,budget=1),sensor)
        self.assertEqual(short["verdict"],"inconclusive")
        for patch in [dict(seed=True),dict(budget=13),dict(sigma=float("nan")),dict(command="bad")]:
            with self.assertRaises(ValueError):
                discover(dict(DEFAULT,**patch),lambda v:self.fail("ran invalid request"))
        with self.assertRaises(ValueError):
            discover(DEFAULT,lambda v:float("inf"))


if __name__=="__main__":
    unittest.main()
