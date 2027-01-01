import shutil
import unittest
from benchmark import evaluate
from explorer import demo


@unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
class Benchmark(unittest.TestCase):
    def test_labels_and_faults(self):
        report = evaluate()
        self.assertEqual(report["labels"], dict(admissible=96, inadmissible=160, unresolved=32))
        for policy in ("Python", "Rust"):
            self.assertEqual(report["scores"][policy]["errors"], 0)
        self.assertEqual(report["scores"]["pass-through"]["invalid_accepted"], 160)
        self.assertEqual(list(report["mutation_errors"].values()), [32]*3)
        self.assertEqual(len(report["rows"]), 288)

    def test_replay(self):
        html = demo()
        self.assertNotIn("EXPLORER_PAYLOAD", html)
        self.assertEqual(demo(), html)
