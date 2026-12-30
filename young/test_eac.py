import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from eac import Instruments, VirtualBench, operations, run_mock
from lab import sample
from test_lab import load

ROOT = Path(__file__).parent


class Runtime(unittest.TestCase):
    def test_no_calls_on_rejection(self):
        for name in ("near", "edge", "far"):
            bench = Mock(spec=Instruments)
            record = run_mock(load(name), 1, bench)
            self.assertEqual(record["status"], "rejected")
            self.assertEqual(bench.mock_calls, [])
            self.assertNotIn("counts", record)

    def test_wire_tampering(self):
        design = load("ready")
        plan = operations(design)
        for altered in (plan[::-1], plan[:-1], plan + plan, plan[:-1]+[["Acquire", 1]],
                        [["Source", [531, 534]]] + plan[1:]):
            bench = Mock(spec=Instruments)
            with self.assertRaises(ValueError):
                run_mock(design, 1, bench, altered)
            self.assertEqual(bench.mock_calls, [])

    def test_virtual_replay(self):
        design = load("ready")
        result = run_mock(design, 7, VirtualBench())
        self.assertEqual(result["counts"], sample(design, 7))
        self.assertEqual(result["operations"], operations(design))
        self.assertEqual(result["mode"], "unverified-mock")

    def test_bad_acquisition(self):
        bench = Mock(spec=Instruments)
        bench.acquire.return_value = [0]*300
        with self.assertRaises(ValueError):
            run_mock(load("ready"), 1, bench)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"result.json"
            cmd = [sys.executable, str(ROOT/"eac.py"), str(ROOT/"cases/edge.json"),
                   "--out", str(path)]
            for flags, code in [([], 2), (["--mock"], 1), (["--mock"], 2)]:
                self.assertEqual(subprocess.run(cmd+flags, capture_output=True).returncode, code)
            self.assertEqual(json.loads(path.read_text())["status"], "rejected")
