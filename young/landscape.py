"""Generate a replayable synthetic campaign without invoking a proof provider."""
import argparse
import hashlib
import json
import math
import random
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

from admission import Profile, Setup, assess

ROOT = Path(__file__).resolve().parent
# One-factor alternatives and faults. Geometry changes are separate scenarios.
CASES = [
    ("control", "visibility_pct", 100),
    ("model", "visibility_pct", 0),
    ("model", "visibility_pct", 50),
    ("model", "frequency_pct", 125),
    ("parametric", "wave_nm", 533),
    ("geometric", "centres_um", 252),
    ("geometric", "rail_mm", 3981),
    ("environmental", "vibration_um", 80),
    ("instrumental", "offset_um", -150),
    ("instrumental", "offset_um", 501),
    ("numerical", "samples", 1),
    ("implementation", "pitch_nm", 50),
    ("operational", "calibrated", False),
]


def signal(s, p, x):
    """Symmetric two-position jitter. All spatial arguments in micrometres."""
    scale = math.pi / (s.wave_nm * s.rail_mm)
    total = 0.0
    for sign in (-1, 1):
        y = x - p.offset_um + sign * p.vibration_um
        u = scale * s.slit_um * y
        envelope = (math.sin(u) / u if u else 1.0) ** 2
        phase = 2 * scale * s.centres_um * y * p.frequency_pct / 100
        total += envelope * (1 + p.visibility_pct / 100 * math.cos(phase)) / 4
    return total


def pixels(s, p):
    for i in range(s.width_um // s.pitch_um):
        left = i * s.pitch_um - s.width_um / 2
        yield round(sum(signal(s, p, left + (j + .5) * s.pitch_um / p.samples)
                        for j in range(p.samples)) / p.samples, 10)


def campaign(seed, extra):
    rng = random.Random(seed)
    cases = CASES + [("instrumental", "offset_um", rng.randint(-600, 600))
                     for _ in range(extra)]
    rows = []
    for i, (kind, field, value) in enumerate(cases):
        s, p = Setup(), Profile()
        if hasattr(s, field):
            s = replace(s, **{field: value})
        else:
            p = replace(p, **{field: value})
        decision = assess(s, p)
        rows.append(dict(id=i, parent=0 if i else None, category=kind,
                         change={field: value}, setup=asdict(s), profile=asdict(p),
                         decision=asdict(decision),
                         prediction=list(pixels(s, p)) if decision.status == "admissible" else None))
    sources = [ROOT / name for name in ("admission.py", "landscape.py", "lakefile.toml",
                                       "lean-toolchain")] + sorted((ROOT / "theory").glob("*.lean"))
    return dict(format="young.profiles/1", origin="synthetic", physical_authority=False,
                verification="B1 tested only", seed=seed, extra=extra,
                sha256={str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
                        for f in sources},
                objective="Compare relative pixel means left to right at fixed control settings",
                comparison="Only compare identical setups. Require independent calibration, "
                           "frozen noise model and selection criteria before collecting data. "
                           "Missing evidence is inconclusive. All candidates may fail.",
                counts=dict(Counter(r["decision"]["status"] for r in rows)), candidates=rows)


def report(data):
    lines = ['<!doctype html><meta charset="utf-8"><title>Young profiles</title>',
             '<style>body{font:16px system-ui;max-width:960px;margin:auto;padding:24px}'
             'td,th{padding:8px;text-align:left;border-bottom:1px solid #ddd}'
             'svg{background:#eef6fa;width:320px}</style>',
             '<h1>Young detector profiles</h1><p>Synthetic · B1 only · no physical authority</p>',
             ' · '.join(f'{v} {k}' for k, v in data['counts'].items()),
             '<p>Each row varies the control. Relative signal (0–1) across 30 mm.</p>',
             '<table><tr><th>Scenario<th>Change<th>Decision<th>Prediction or reason']
    for r in data['candidates']:
        field, value = next(iter(r['change'].items()))
        outcome = ', '.join(r['decision']['reasons'])
        if r['prediction']:
            points = ' '.join(f'{i+.5},{100*(1-y):.2f}' for i, y in enumerate(r['prediction']))
            outcome = (f'<svg viewBox="0 0 600 100"><polyline points="{points}" '
                       'fill="none" stroke="#075985" stroke-width="2"/></svg>')
        lines.append(f'<tr><td>{r["id"]} · {r["category"]}<td>{field} = {value}'
                     f'<td>{r["decision"]["status"]}<td>{outcome}')
    return '\n'.join(lines) + '</table>'


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--extra", type=int, default=0)
    args = parser.parse_args()
    if not 0 <= args.extra <= 1000:
        parser.error("extra must be between 0 and 1000")
    result = campaign(args.seed, args.extra)
    args.output.mkdir()
    raw = json.dumps(result, sort_keys=True, allow_nan=False).encode()
    (args.output / "campaign.json").write_bytes(raw)
    (args.output / "index.html").write_text(report(result), encoding="utf-8")
    print(hashlib.sha256(raw).hexdigest(), result["counts"])
