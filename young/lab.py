"""Independent rational reference and CPU preview. No hardware or API access."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import random

FIELDS = "wave_nm distance_mm separation_um pitch_um width_um".split()


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def check(spec):
    if type(spec) != dict or set(spec) != set(FIELDS + ["slit_um", "events"]):
        raise ValueError("unexpected fields")
    def valid(x):
        return type(x) is int and 1 <= x <= 1000000
    for field in FIELDS:
        pair = spec[field]
        if (type(pair) != list or len(pair) != 2 or not all(map(valid, pair))
                or pair[0] > pair[1]):
            raise ValueError(field)
    if not all(valid(spec[f]) for f in ("slit_um", "events")):
        raise ValueError("slit or event count")
    if spec["slit_um"] >= spec["separation_um"][0]:
        raise ValueError("overlapping slits")
    if spec["width_um"][0] % spec["pitch_um"][0]:
        raise ValueError("nominal detector requires whole pixels")
    w, l, d, p, width = (spec[k] for k in FIELDS)
    low = Fraction(w[0]*l[0], d[1])
    high = Fraction(w[1]*l[1], d[0])
    return dict(sampling=low >= 4*p[1], coverage=5*high <= width[0],
                min_pixels=float(low/p[1]), min_periods=float(width[0]/high))


def sample(spec, seed, *, incoherent=False):
    verdict = check(spec)
    if not (verdict["sampling"] and verdict["coverage"]):
        raise ValueError("outside design limits")
    w, l, d, p, width = (spec[k][0] for k in FIELDS)
    count = width // p
    rng = random.Random(seed)
    # Uniform proposals on active detector. Rejection yields pixel integrals.
    bins = [0]*count
    remaining = spec["events"]
    for _ in range(5000000):
        x = rng.random()
        phase = math.pi*(x-.5)*width/(w*l)
        z = phase*spec["slit_um"]
        amp = (math.sqrt(.5) if incoherent else math.cos(phase*d))*(math.sin(z)/z if z else 1)
        if rng.random() < amp*amp:
            bins[min(int(x*count), count-1)] += 1
            remaining -= 1
            if not remaining:
                return bins
    raise ValueError("preview proposal budget exhausted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.case.read_text(), object_pairs_hook=unique)
        record = dict(mode="unverified reference", design=spec, seed=args.seed, **check(spec))
        if record["sampling"] and record["coverage"]:
            record["counts"] = sample(spec, args.seed)
        result = json.dumps(record)
        if args.out:
            args.out.write_text(result+"\n")
        else:
            print(result)
        if "counts" not in record:
            raise SystemExit(1)
    except (ValueError, OSError) as error:
        parser.error(str(error))
