"""Create deterministic offline input archives. Never submit a run."""
import hashlib
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile, ZipInfo

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    out = Path(mkdtemp(prefix="young-inputs-"))
    for i, name in enumerate(("HANDOFF", "EXECUTION", "ORCHESTRATION"), 1):
        source = root / (name + ".md")
        data = source.read_bytes()
        assert data.count(b"```rust") == 1
        dest = out / f"{i}-{name.lower()}.zip"
        with ZipFile(dest, "x") as archive:
            archive.writestr(ZipInfo(source.name), data)
        with ZipFile(dest) as archive:
            assert archive.namelist() == [source.name]
            assert archive.read(source.name) == data
        print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest)
