"""Budgeted virtual design search. Does not compile hardware commands."""
from itertools import product
import random
import numpy as np
from backends.fast_analytical import Design, Analytical
from models import ApparatusConfig, DetectorModel, Protocol, sampling_ok

BOUNDS = dict(slit_um=(10., 70.), separation_um=(100., 650.),
              distance_mm=(450., 3900.), wavelength_nm=(405., 690.),
              exposure_s=(.001, .025))
MODES = {"fine": 25, "standard": 100, "coarse": 200}
ANGLES = (None, 0, 45, 90)
GRID = tuple(product((2, 1, 3), MODES, ANGLES, ANGLES))


def design(spec):
    if set(spec) != set(BOUNDS) | {"slits", "mode", "tag", "analyser"}:
        raise ValueError("unknown specification")
    for key, (lo, hi) in BOUNDS.items():
        if type(spec[key]) not in (int, float) or not lo <= spec[key] <= hi:
            raise ValueError(key)
    n, tag = spec["slits"], spec["tag"]
    if (type(n) is not int or n not in (1, 2, 3) or spec["mode"] not in MODES
            or any(x is not None and (type(x) is not int or x not in ANGLES)
                   for x in (tag, spec["analyser"]))):
        raise ValueError("unsupported")
    a = ApparatusConfig(spec["wavelength_nm"], spec["distance_mm"], spec["separation_um"],
                        spec["slit_um"], 1000., n)
    d = DetectorModel(MODES[spec["mode"]], .8, 1, 10, 2, 12000, 14)
    tags = () if tag is None else tuple(tag if i%2 else 0 for i in range(n))
    return Design(a, d, Protocol(spec["exposure_s"]), tags, spec["analyser"])


def evaluate(spec, score=None):
    row = dict(schema="young.virtual/1", specification=spec, physical_authority=False,
               orchestration="offline only", execution="withheld", cost=1.)
    try:
        b = design(spec)
        if not sampling_ok(b.bench, b.sensor):
            raise ValueError("undersampled")
        if b.bench.fresnel_number > .1:
            raise ValueError("approximation-inapplicable")
        cost = 1 + 100*b.protocol.exposure_s + .1*len(b.tags_deg) + .1*(b.analyser_deg is not None)
        if score is None:
            x = np.linspace(-18000, 18000, 49)
            f = Analytical().predict
            raw = float(np.sqrt(np.mean((f(b, x, 1)-f(b, x, 0))**2)))
        else:
            raw = float(score(b))
        if not np.isfinite(raw) or raw < 0:
            raise ValueError("invalid objective")
        row.update(cost=cost, score=raw, utility=raw/cost, execution="simulated",
                   status="eligible" if raw > 0 else "low-information")
    except ValueError as e:
        row.update(status=str(e) if str(e) in ("unsupported", "approximation-inapplicable")
                   else "invalid", reason=str(e))
    return row


def search(seed, budget=48, strategy="hybrid", score=None):
    if strategy not in ("hybrid", "grid", "random") or budget < 1:
        raise ValueError("search settings")
    rng = random.Random(seed)
    grid = list(GRID)
    rng.shuffle(grid)
    rows, best = [], None
    for i in range(budget):
        topology = grid[i % len(grid)] if strategy == "grid" else rng.choice(GRID)
        spec = dict(zip(("slits", "mode", "tag", "analyser"), topology))
        for key, (lo, hi) in BOUNDS.items():
            spec[key] = lo+(hi-lo)*(.25 if (i//(2**list(BOUNDS).index(key)))%2 else .75
                                     ) if strategy == "grid" else rng.uniform(lo, hi)
        if strategy == "hybrid" and best and i%2:
            parent = best["specification"]
            for k in spec:
                if k in BOUNDS:
                    lo, hi = BOUNDS[k]
                    spec[k] = min(hi, max(lo, rng.gauss(parent[k], (hi-lo)/8)))
                elif rng.random() < .75:
                    spec[k] = parent[k]
        if i == 0:
            spec = dict(slit_um=40., separation_um=200., wavelength_nm=532., distance_mm=2500.,
                        exposure_s=.01, slits=2, mode="standard", tag=None, analyser=None)
        row = evaluate(spec, score)
        rows.append(row)
        if row["status"] == "eligible" and (best is None or row["utility"] > best["utility"]):
            best = row
    return dict(strategy=strategy, seed=seed, evaluations=rows, best=best)
