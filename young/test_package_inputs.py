import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from package_inputs import build


class Inputs(unittest.TestCase):
    def test_isolated_reproducible_archives(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            first, second = list(build(Path(a))), list(build(Path(b)))
            self.assertEqual(len(first), 3)
            for i, (x, y) in enumerate(zip(first, second), 1):
                self.assertEqual(x.read_bytes(), y.read_bytes())
                with ZipFile(x) as z:
                    meta = json.loads(z.read("manifest.json"))
                    self.assertEqual(meta["stage"], i)
                    self.assertEqual(set(z.namelist()), {
                        ("HANDOFF.md", "EXECUTION.md", "ORCHESTRATION.md")[i-1],
                        "manifest.json", "lean-toolchain", "lakefile.toml",
                        "theory/Design.lean", "theory/Optics.lean", "theory/Envelope.lean", "theory/Protocol.lean", "theory/Bridge.lean"})
                    for p, digest in meta["sha256"].items():
                        self.assertEqual(hashlib.sha256(z.read(p)).hexdigest(), digest)
