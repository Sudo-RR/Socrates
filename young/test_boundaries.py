"""Review items 4.1-4.3: agent/evaluator separation, assurance, manifest validation."""
import copy
import json
import unittest
from agents.instrument import Instrument
from agents.manifest import (CAPABILITIES, authorise_execution, check, compile_manifest,
                             validate_manifest)
from agents.search import candidate_positions
from benchmarks.run_full_demo import finish, launch, truth_for

REF = CAPABILITIES["reference"]


def good():
    return compile_manifest(REF, candidate_positions(REF)[::8])


class AgentChannel(unittest.TestCase):
    def setUp(self):
        self.proc, self.audit = launch(truth_for("S1-particle-wave", 7, "shot-read"))
        self.instrument = Instrument(self.proc.stdin, self.proc.stdout)

    def tearDown(self):
        self.report = finish(self.proc, self.audit)

    def test_only_public_operations(self):
        self.assertIn("modes", self.instrument.capabilities())
        self.assertEqual(self.instrument.execute(good())["status"], "ok")
        for op in ("audit", "truth", "debug", None):
            reply = self.instrument._ask(dict(op=op))
            self.assertEqual(reply["status"], "error")
            text = json.dumps(reply)
            for secret in ("physics", "faults", "visibility", "decisions", "spent"):
                self.assertNotIn(secret, text)
        self.assertEqual(self.instrument._ask([1, 2])["status"], "error")

    def test_agent_holds_no_process_handle(self):
        self.assertEqual(set(vars(self.instrument)), {"_requests", "_replies"})

    def test_malformed_manifests_refused_at_the_instrument(self):
        m = good()
        cases = []
        for path, value in [(("schema",), "young.eac/1"), (("physical_authority",), True),
                            (("specification", "shutter"), "half"),
                            (("orchestration", "batch"), 999),
                            (("specification", "pitch_um"), 60),
                            (("specification", "positions_um"), [5, 5, 7]),
                            (("specification", "positions_um"), [7, 5]),
                            (("specification", "slit_um"), 40.0),
                            (("specification", "tag_deg"), True),
                            (("execution", "divisor"), 3)]:
            bad = copy.deepcopy(m)
            target = bad
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            cases.append(bad)
        missing = copy.deepcopy(m)
        del missing["specification"]["shutter"]
        cases += [missing, dict(m, extra=1), "not a manifest", None]
        for bad in cases:
            reply = self.instrument.execute(bad)
            self.assertEqual(reply["status"], "refused", bad)
            self.assertTrue(validate_manifest(bad) if isinstance(bad, dict) else True)


class Assurance(unittest.TestCase):
    def test_classes_and_physical_policy(self):
        covered = check(good())
        self.assertEqual(covered["assurance"], "formally-covered")
        spec = dict(REF, slits=3, slit_um=20., separation_um=100.)
        runtime = check(compile_manifest(spec, candidate_positions(spec)[::8]))
        self.assertTrue(runtime["admitted"])
        self.assertEqual(runtime["assurance"], "runtime-checked")
        tagged = dict(REF, tag=90, analyser=45)
        self.assertEqual(check(compile_manifest(tagged, [0, 100]))["assurance"], "runtime-checked")
        rejected = check(compile_manifest(dict(REF, separation_um=40.), [0]))
        self.assertEqual(rejected["assurance"], "rejected")
        for v in (covered, runtime, rejected):
            self.assertFalse(authorise_execution(v, "physical"))
        self.assertTrue(authorise_execution(covered, "simulation"))
        self.assertTrue(authorise_execution(runtime, "simulation"))
        self.assertFalse(authorise_execution(rejected, "simulation"))
        self.assertFalse(authorise_execution(covered, "anything else"))
