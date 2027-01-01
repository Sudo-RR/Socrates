import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from execution import CRATE, authorize


@unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
class Execution(unittest.TestCase):
    def test_acceptance(self):
        self.assertEqual(hashlib.sha256((CRATE / "src/lib.rs").read_bytes()).hexdigest(),
                         "c371c0b2dfaeb8092dd442cf33c1987cdb1e9b4bf6563ec0071f6a0b2c324062")
        with tempfile.TemporaryDirectory() as tmp:
            dest = shutil.copytree(CRATE, Path(tmp) / "crate", ignore=shutil.ignore_patterns("target"))
            shutil.copyfile(CRATE.parent / "execution_tests.rs", dest / "tests/acceptance.rs")
            for flags in ([], ["--release"]):
                subprocess.run(["cargo", "test", "--offline", "--locked", *flags],
                               cwd=dest, check=True)

    def test_same_snapshot(self):
        state = dict(w=532, l=750, d=248, a=40, power=100, divisor=100, ms=10,
                     online=True, mounted=True, tuned=True, interlock=True, settled=True,
                     dark=2, remaining=10, filter_divisor=100, wavelength=532,
                     valid_for=500, spent=400, budget=500, batch=100)
        self.assertTrue(authorize(**state))
        for change in [dict(interlock=False), dict(remaining=9), dict(valid_for=499),
                       dict(budget=499), dict(spent=2**32-1), dict(tuned=False)]:
            self.assertFalse(authorize(**(state | change)))
        with self.assertRaises(TypeError):
            authorize(**(state | dict(online=1)))

    def test_acquisition_gate(self):
        from unittest.mock import Mock
        from eac import Instruments, run_mock
        from test_lab import load

        bench = Mock(spec=Instruments)
        live = dict(power=100, divisor=100, ms=10, online=True, mounted=True,
                    tuned=True, interlock=False, settled=True, dark=1, remaining=10,
                    filter_divisor=100, wavelength=531, valid_for=10000, spent=0, budget=10000)
        for change in [dict(), dict(interlock=True, budget=9999)]:
            result = run_mock(load("ready"), 1, bench, snapshot=lambda: live | change)
            self.assertEqual(result["execution"], "denied")
            bench.acquire.assert_not_called()
        bench.acquire.return_value = [10000] + [0] * 299
        result = run_mock(load("ready"), 1, bench, snapshot=lambda: live | dict(interlock=True))
        self.assertEqual(result["status"], "simulated")
        bench.acquire.assert_called_once_with(10000, 1)
