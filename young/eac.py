"""Young v1 reference runner. Only the explicitly selected mock is available."""
import argparse
import json
from pathlib import Path
from typing import Protocol

from lab import check, sample, unique

Interval = tuple[int, int]


class Instruments(Protocol):
    def source(self, wave_nm: Interval) -> None: ...
    def slits(self, slit_um: int, separation_um: Interval) -> None: ...
    def detector(self, distance_mm: Interval, pitch_um: Interval, width_um: Interval) -> None: ...
    def acquire(self, events: int, seed: int) -> list[int]: ...


class VirtualBench:
    """Reconstruct the apparatus from operations alone, never from the input file."""

    def source(self, wave_nm):
        self.settings = dict(wave_nm=list(wave_nm))

    def slits(self, slit_um, separation_um):
        self.settings.update(slit_um=slit_um, separation_um=list(separation_um))

    def detector(self, distance_mm, pitch_um, width_um):
        self.settings.update(distance_mm=list(distance_mm), pitch_um=list(pitch_um),
                             width_um=list(width_um))

    def acquire(self, events, seed):
        return sample(dict(self.settings, events=events), seed)


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def operations(d):
    """Canonical wire representation of the four Rust enum variants."""
    return [
        ["Source", d["wave_nm"]],
        ["Slits", d["slit_um"], d["separation_um"]],
        ["Detector", d["distance_mm"], d["pitch_um"], d["width_um"]],
        ["Acquire", d["events"]],
    ]


def run_mock(design, seed, bench: Instruments, plan=None, *, snapshot=None):
    """Optional plan input exercises the future adapter boundary in tests."""
    verdict = check(design)
    record = dict(schema="young/run-v1", mode="unverified-mock", seed=seed,
                  design=design, checks=verdict, operations=[], status="rejected")
    if not (verdict["sampling"] and verdict["coverage"]):
        return record

    expected = operations(design)
    if plan is None:
        plan = expected
    # Compare all operations before any side effect. JSON distinguishes True from 1.
    if encode(plan) != encode(expected):
        raise ValueError("plan differs from approved configuration")
    source, slits, detector, acquire = expected
    bench.source(tuple(source[1]))
    bench.slits(slits[1], tuple(slits[2]))
    bench.detector(*(tuple(pair) for pair in detector[1:]))
    if snapshot is not None:
        from execution import authorize
        # The command uses lower endpoints of the validated tolerance box.
        record["execution"] = "denied"
        if not authorize(w=source[1][0], l=detector[1][0], d=slits[2][0],
                         a=slits[1], batch=acquire[1], **snapshot()):
            return record
        record["execution"] = "allowed"
    counts = bench.acquire(acquire[1], seed)
    pixels = design["width_um"][0] // design["pitch_um"][0]
    if (len(counts) != pixels or any(type(n) is not int or n < 0 for n in counts)
            or sum(counts) != acquire[1]):
        raise ValueError("inconsistent detector output")
    return dict(record, status="simulated", counts=counts, operations=expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock", action="store_true", required=True)
    parser.add_argument("design", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        design = json.loads(args.design.read_text(), object_pairs_hook=unique)
        result = run_mock(design, args.seed, VirtualBench())
        with args.out.open("x") as stream:
            stream.write(encode(result) + "\n")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(result["mode"], result["status"], args.out)
    return int(result["status"] == "rejected")


if __name__ == "__main__":
    raise SystemExit(main())
