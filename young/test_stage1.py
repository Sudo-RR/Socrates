from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from landscape import ROOT, campaign


class StageOne(unittest.TestCase):
    def test_disagreement_blocks_export(self):
        with patch("landscape.rust_status", return_value=["inadmissible"] * 13):
            with self.assertRaisesRegex(ValueError, "disagreement"):
                campaign(42, 0, rust=True)

    @unittest.skipUnless(shutil.which("cargo"), "Rust toolchain unavailable")
    def test_stage_one(self):
        src = ROOT / "young_protocol"
        self.assertEqual(hashlib.sha256((src / "src/lib.rs").read_bytes()).hexdigest(),
                         "6ed65fd4fdaee77b3bc2ceddc96049393fb7fafa5ec19b10d2c93e845da8009a")
        with tempfile.TemporaryDirectory() as temp:
            dest = shutil.copytree(src, Path(temp) / "crate", ignore=shutil.ignore_patterns("target"))
            tests = subprocess.check_output([sys.executable, "acceptance.py"], cwd=ROOT)
            (dest / "tests/young_acceptance.rs").write_bytes(tests)
            for flags in ([], ["--release"]):
                subprocess.run(["cargo", "test", "--offline", "--locked", *flags],
                               check=True, cwd=dest)
        self.assertEqual(campaign(42, 20, rust=True)["candidates"], campaign(42, 20)["candidates"])
