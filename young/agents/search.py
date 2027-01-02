"""Budgeted hybrid search over optical topology and continuous settings.

Every proposal is compiled to a manifest and judged by the Rust checker
before any scoring. The optimiser is untrusted: it only ranks admitted
designs. No hardware commands are issued here.
"""
from itertools import product
import random

import numpy as np

from agents.manifest import CAPABILITIES, check, compile_manifest
from agents.theories import Unsupported

CAPS = CAPABILITIES
BOUNDS = dict(slit_um=(10., 70.), separation_um=(100., 650.), distance_mm=(450., 3900.),
              wavelength_nm=(405., 690.), exposure_s=(.001, .025), power=(1., 149.))
MODES = tuple(CAPS["modes"])
ANGLES = (None, 0, 45, 90)
GRID = tuple(product((2, 1, 3), MODES, ANGLES, ANGLES))
CANDIDATES = 64


def candidate_positions(spec):
    """Uniform candidate pixels out to beyond the second envelope zero."""
    pitch = CAPS["modes"][spec["mode"]]
    window = 50*round(spec["distance_mm"]) - pitch/2 - 1  # manifest uses whole millimetres
    reach = 2.5*spec["wavelength_nm"]*spec["distance_mm"]/spec["slit_um"]
    return np.round(np.linspace(-1, 1, CANDIDATES)*min(window, reach)).astype(int).tolist()


def cost(spec):
    return (1 + 100*spec["exposure_s"] + .1*(spec["tag"] is not None)
            + .1*(spec["analyser"] is not None))


def valid(spec):
    if set(spec) != set(BOUNDS) | {"slits", "mode", "tag", "analyser"}:
        raise ValueError("unknown specification")
    for key, (lo, hi) in BOUNDS.items():
        if type(spec[key]) not in (int, float) or not lo <= spec[key] <= hi:
            raise ValueError(key)
    if spec["slits"] not in (1, 2, 3) or spec["mode"] not in CAPS["modes"]:
        raise ValueError("unsupported")
    for angle in (spec["tag"], spec["analyser"]):
        if angle is not None and angle not in CAPS["angles"]:
            raise ValueError("unsupported")


def evaluate(spec, score):
    """score(spec, manifest) -> dict(bits=..., ...) or raises Unsupported."""
    row = dict(schema="young.virtual/2", specification=spec, physical_authority=False,
               execution="withheld")
    try:
        valid(spec)
        manifest = compile_manifest(spec, candidate_positions(spec))
    except ValueError as exc:
        return dict(row, status="invalid", reason=str(exc))
    verdict = check(manifest)
    row["verdict"] = verdict
    if not verdict["admitted"]:
        status = ("approximation-inapplicable" if verdict["reasons"] == ["far_field"]
                  else "invalid")
        return dict(row, status=status, reason=",".join(verdict["reasons"]))
    try:
        result = score(spec, manifest)
    except Unsupported as exc:
        return dict(row, status="unsupported", reason=str(exc))
    c = cost(spec)
    bits = float(result["bits"])
    if not np.isfinite(bits) or bits < 0:
        return dict(row, status="invalid", reason="objective")
    return dict(row, **result, cost=c, utility=bits/c,
                status="eligible" if bits > 1e-3 else "low-information")


def _sample(rng, strategy, i, grid):
    if strategy == "grid":
        topology = grid[i % len(grid)]
    else:
        topology = rng.choice(GRID)
    spec = dict(zip(("slits", "mode", "tag", "analyser"), topology))
    for j, (key, (lo, hi)) in enumerate(BOUNDS.items()):
        if strategy == "grid":
            spec[key] = lo + (hi-lo)*(.25 if (i//(2**j)) % 2 else .75)
        else:
            spec[key] = rng.uniform(lo, hi)
    return spec


def search(seed, budget, score, strategy="hybrid", start=None, anchors=()):
    """Equal evaluation budget for every strategy. start: incumbent spec; anchors:
    further known-admissible settings (e.g. the declared reference) for the sweep."""
    if strategy not in ("hybrid", "grid", "random") or budget < 1:
        raise ValueError("search settings")
    rng = random.Random(seed)
    grid = list(GRID)
    rng.shuffle(grid)
    rows, best = [], None
    for i in range(budget):
        spec = _sample(rng, strategy, i, grid)
        parent = best["specification"] if best else start
        bases = [b for b in (parent, *anchors) if b]
        if strategy == "hybrid" and bases and i < budget//2:
            # Discrete sweep: a new topology at known-admissible continuous settings.
            base = bases[i % len(bases)]
            spec = dict(base, **dict(zip(("slits", "mode", "tag", "analyser"), grid[i % len(grid)])))
        elif strategy == "hybrid" and parent and i % 2:
            for k in spec:
                if k in BOUNDS:
                    lo, hi = BOUNDS[k]
                    spec[k] = min(hi, max(lo, rng.gauss(parent[k], (hi-lo)/8)))
                elif rng.random() < .75:
                    spec[k] = parent[k]
        row = evaluate(spec, score)
        row["index"] = i
        rows.append(row)
        if row["status"] == "eligible" and (best is None or row["utility"] > best["utility"]):
            best = row
    return dict(strategy=strategy, seed=seed, evaluations=rows, best=best)
