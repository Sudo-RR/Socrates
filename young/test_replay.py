import ast
import json
from pathlib import Path
import unittest
from benchmarks.run_full_demo import investigate, run
from investigation import verify

HERE = Path(__file__).resolve().parent


class Replay(unittest.TestCase):
    def test_deterministic_trace_and_tamper(self):
        scenarios = ["S1-particle-wave", "S3-undersampling"]
        a = run("a"*40, scenarios=scenarios)
        raw = a.export()
        self.assertEqual(raw, run("a"*40, scenarios=scenarios).export())
        verify(raw, a.head)
        with self.assertRaises(ValueError):
            verify(raw.replace(b"shot-read", b"counterfeit", 1), a.head)
        events = json.loads(raw)["events"]
        kinds = {e["kind"] for e in events}
        self.assertTrue({"Theory", "Proposal", "Decision", "Observation", "Posterior",
                         "Analysis", "Assessment"} <= kinds)
        rejected = [e for e in events if e["kind"] == "Decision" and e["data"]["status"] == "rejected"]
        self.assertTrue(any("sampling" in e["data"]["reasons"] for e in rejected))

    def test_agent_never_sees_truth(self):
        # Agent code imports no evaluator module, and the truth never enters its journal
        # before the evaluator's disclosure record.
        for path in (HERE/"agents").glob("*.py"):
            tree = ast.parse(path.read_text())
            names = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
                     for a in n.names} | {n.module or "" for n in ast.walk(tree)
                                          if isinstance(n, ast.ImportFrom)}
            self.assertFalse(any("benchmarks" in x or "world" in x for x in names), path)
        log = run("b"*40, scenarios=["S4a-partial-coherence-faults"])
        events = json.loads(log.export())["events"]
        agent = [e for e in events if not e["id"].endswith("/evaluator")]
        text = json.dumps(agent)
        self.assertNotIn('"faults"', text)
        self.assertNotIn('"flux_scale"', text)

    def test_closed_loop_on_both_backends(self):
        for backend in ("analytical", "shot-read"):
            result, truth = investigate("S2-ideal-finite", 3, backend)
            self.assertEqual(result["category"], "correct", (result, truth))
            self.assertEqual(result["instrument"]["refused"], 0)
            self.assertGreater(result["batches"], 1)
