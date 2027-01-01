import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from campaign_runner import ROOT, run
from test_lab import load


@unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
class Dispatch(unittest.TestCase):
    def setUp(self):
        self.jobs = [dict(load("ready"), wave_nm=[w, w+2], events=1000)
                     for w in (600, 531, 531)]

    def test_acceptance(self):
        src = ROOT / "young_dispatch"
        self.assertEqual(hashlib.sha256((src / "src/lib.rs").read_bytes()).hexdigest(),
                         "e04e814a7440c655cd2b10d4827f9c720d4225f5f963ef2e17d12adf70637b52")
        with tempfile.TemporaryDirectory() as tmp:
            dest = shutil.copytree(src, Path(tmp) / "crate", ignore=shutil.ignore_patterns("target"))
            shutil.copyfile(ROOT / "dispatch_tests.rs", dest / "tests/acceptance.rs")
            for flags in ([], ["--release"]):
                subprocess.run(["cargo", "test", "--manifest-path", str(dest / "Cargo.toml"),
                                "--offline", "--locked", *flags], cwd=ROOT, check=True)

    def test_stable_and_exact(self):
        data = run(self.jobs, 3000)
        self.assertEqual(data, run(self.jobs, 3000))
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["spent"], 3000)
        self.assertEqual([(r["id"], sum(r["counts"])) for r in data["observations"]],
                         [(1, 1000), (2, 1000), (0, 1000)])
        self.assertIn("step 1 3 2 1000", data["trace"])
        self.assertIn("step 2 3 0 2000", data["trace"])

    def test_denial(self):
        for fault, budget, spent in [("busy:1", 3000, 0), ("interlock:2", 3000, 1000),
                                     ("none", 2999, 2000)]:
            data = run(self.jobs, budget, fault=fault)
            self.assertEqual(data["status"], "stop")
            self.assertEqual(data["spent"], spent)
            self.assertEqual(len(data["observations"]), spent // 1000)

    def test_design_rejection(self):
        self.jobs[-1] = load("near")
        data = run(self.jobs, 3000)
        self.assertEqual(data["status"], "reject")
        self.assertEqual(data["observations"], [])
