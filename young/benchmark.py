"""Contract fixtures independent of the 13 landscape examples."""
import hashlib
import json
from collections import Counter
from dataclasses import asdict, replace
from itertools import product

from landscape import ROOT, Setup, Profile, assess, rust_status

OK, BAD, UNKNOWN = "admissible", "inadmissible", "unresolved"


def corpus():
    # Labels are assigned by fixture construction before either validator runs.
    for v, f, samples in product((0, 1, 73, 100), (50, 99, 150, 200), (16, 64)):
        p = Profile(visibility_pct=v, frequency_pct=f, samples=samples)
        for name, s, q, label in [
            ("lower", Setup(wave_nm=400, rail_mm=100, centres_um=100, slit_um=5),
             replace(p, offset_um=-500), OK),
            ("upper", Setup(wave_nm=700, rail_mm=3980, centres_um=796, slit_um=90),
             replace(p, vibration_um=100, offset_um=500), OK),
            ("pitch", Setup(pitch_um=200), replace(p, pitch_nm=200000), OK),
            ("travel", Setup(rail_mm=99), p, BAD),
            ("conversion", Setup(pitch_um=200), replace(p, pitch_nm=199999), BAD),
            ("calibration", Setup(calibrated=False), p, BAD),
            ("signed", Setup(), replace(p, offset_um=-(2**31)), BAD),
            ("multiple", Setup(wave_nm=701), replace(p, samples=0, vibration_um=101), BAD),
            ("sampling", Setup(), replace(p, samples=63 if samples == 64 else 17), UNKNOWN),
        ]:
            yield name, s, q, label


def evaluate():
    fixtures = list(corpus())
    records = [(s, p) for _, s, p, _ in fixtures]
    reference = [assess(s, p).status for s, p in records]
    rust = rust_status(records)
    outputs = {"pass-through": [OK]*len(records), "Python": reference, "Rust": rust}
    rows = []
    for i, ((name, s, p, label), _, _) in enumerate(zip(fixtures, reference, rust, strict=True)):
        rows.append(dict(case=name, setup=asdict(s), profile=asdict(p), expected=label,
                         results={k: v[i] for k, v in outputs.items()}))

    def score(values):
        pairs = Counter((r["expected"], v) for r, v in zip(rows, values, strict=True))
        return dict(invalid_accepted=pairs[BAD, OK], valid_lost=pairs[OK, BAD]+pairs[OK, UNKNOWN],
                    unresolved=pairs[UNKNOWN, UNKNOWN],
                    errors=sum(n for (x, y), n in pairs.items() if x != y))

    # Single-policy fault injections in the Python baseline only.
    mutations = {}
    for name, fix in {
        "ignore calibration": lambda s, p: (replace(s, calibrated=True), p),
        "ignore pitch conversion": lambda s, p: (s, replace(p, pitch_nm=1000*s.pitch_um)),
        "force supported quadrature": lambda s, p: (s, replace(p, samples=32)),
    }.items():
        mutations[name] = score([assess(*fix(s, p)).status for s, p in records])["errors"]
    return dict(labels=dict(Counter(r["expected"] for r in rows)),
                scores={k: score(v) for k, v in outputs.items()}, mutation_errors=mutations,
                digest=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                sources={f: hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in
                         ("benchmark.py", "admission.py", "landscape.py", "young_protocol/src/lib.rs",
                          "young_protocol/examples/profile.rs")}, rows=rows)


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
