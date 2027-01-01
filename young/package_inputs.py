"""Offline, deterministic proof inputs. No upload, token or account access."""
import hashlib
import json
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SHARED = ("lean-toolchain", "lakefile.toml", "theory/Design.lean",
          "theory/Optics.lean", "theory/Envelope.lean", "theory/Protocol.lean", "theory/Bridge.lean")
STAGES = ("HANDOFF", "EXECUTION", "ORCHESTRATION")


def build(out):
    for i, name in enumerate(STAGES, 1):
        names = (name + ".md", *SHARED)
        inputs = {path: (ROOT / path).read_bytes() for path in names}
        if inputs[names[0]].count(b"```rust") != 1:
            raise ValueError("Expected one Rust interface")
        manifest = {"stage": i, "request": names[0], "sha256": {
            path: hashlib.sha256(data).hexdigest() for path, data in inputs.items()
        }}
        inputs["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
        dest = out / f"young-v3-{i}-{name.lower()}.zip"
        with ZipFile(dest, "x") as archive:
            for path, data in inputs.items():
                archive.writestr(ZipInfo(path), data)
        with ZipFile(dest) as archive:
            if archive.namelist() != list(inputs) or any(
                archive.read(p) != data for p, data in inputs.items()
            ):
                raise ValueError("Archive mismatch")
        yield dest


if __name__ == "__main__":
    for archive in build(Path(mkdtemp(prefix="young-v3-"))):
        print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive)
