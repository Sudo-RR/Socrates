"""Sequential synthetic discrimination with independent, data-only design proposals."""
import argparse
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from campaign_runner import run
from lab import check, unique
from landscape import ROOT, Profile, Setup, pixels, rust_status

MODELS = {"Coherent": (100, 100), "No fringes": (0, 100),
          "Half visibility": (50, 100), "Faster fringes": (100, 125)}
ROUNDS, EVENTS, ALPHA = 3, 120, .01


def normalize(xs):
    total = math.fsum(xs)
    return [x / total for x in xs]


def proposals(spec):
    if type(spec) is not dict or set(spec) != {"author", "intent", "wave_nm", "rail_mm"}:
        raise ValueError("expected proposal grid")
    for key in ("author", "intent"):
        if type(spec[key]) is not str or not 1 <= len(spec[key]) <= 500:
            raise ValueError(key)
    for key in ("wave_nm", "rail_mm"):
        values = spec[key]
        if (type(values) is not list or not 1 <= len(values) <= 8
                or any(type(x) is not int or not 1 <= x <= 100000 for x in values)
                or len(set(values)) != len(values)):
            raise ValueError(key)
    setups = [Setup(wave_nm=w, rail_mm=l, pitch_um=100)
              for w in spec["wave_nm"] for l in spec["rail_mm"]]
    profiles = [Profile(v, f, pitch_nm=100000) for v, f in MODELS.values()]
    gates = iter(rust_status([(s, p) for s in setups for p in profiles]))
    pool = []
    for s in setups:
        statuses = [next(gates) for _ in profiles]
        if len(set(statuses)) != 1:
            raise RuntimeError("model-dependent admission")
        w, l = s.wave_nm, s.rail_mm
        design = dict(wave_nm=[w, w+2], distance_mm=[l, l+20], separation_um=[248, 252],
                      pitch_um=[100, 106], width_um=[30000, 30100], slit_um=40, events=EVENTS)
        limits = check(design)
        reason = None
        if statuses[0] != "admissible":
            reason = "profile domain"
        elif not limits["sampling"] or not limits["coverage"]:
            reason = "spacing study limits"
        pool.append(dict(design=design, setup=asdict(s), statuses=statuses, exclusion=reason,
                         predictions={} if reason else {
                             k: normalize(list(pixels(s, p))) for k, p in zip(MODELS, profiles)}))
    return pool


def gain(predictions, weights):
    """Mutual information in bits for a single detection, equal cost per setup."""
    mix = [sum(weights[k]*predictions[k][j] for k in weights)
           for j in range(len(next(iter(predictions.values()))))]
    return sum(weights[k]*sum(p*math.log2(p/q) for p, q in zip(predictions[k], mix) if p)
               for k in weights)


def update(predictions, weights, counts):
    if (len(counts) != len(next(iter(predictions.values()))) or sum(counts) != EVENTS
            or any(type(x) is not int or x < 0 for x in counts)):
        raise ValueError("invalid batch")
    # Pre-observation pixel sets. For each model test one half-detector and
    # one region per rival. Union bound over all four tests and three looks.
    limit = math.sqrt(math.log(2*len(predictions)*ROUNDS/ALPHA)/(2*EVENTS))
    gaps, scores = {}, {}
    for k, prior in weights.items():
        p = predictions[k]
        regions = [range(len(p)//2)] + [
            [j for j, x in enumerate(q) if x > p[j]] for name, q in predictions.items() if name != k]
        gaps[k] = max(abs(sum(counts[j]/EVENTS - p[j] for j in region)) for region in regions)
        if gaps[k] <= limit:
            scores[k] = math.log(prior) + sum(n*math.log(x) for n, x in zip(counts, p) if n)
    if not scores:
        return {}, gaps, limit
    best = max(scores.values())
    return dict(zip(scores, normalize([math.exp(max(-700, x-best)) for x in scores.values()]))), gaps, limit


def study(pool, scenario, seed):
    if scenario not in ("coherent", "incoherent", "stuck"):
        raise ValueError(scenario)
    weights = dict.fromkeys(MODELS, 1/len(MODELS))
    available = [i for i, e in enumerate(pool) if not e["exclusion"]]
    steps = []
    remaining = ROUNDS * EVENTS
    while available and len(steps) < ROUNDS and len(weights) > 1:
        scores = {str(i): gain(pool[i]["predictions"], weights) for i in available}
        i = int(max(scores, key=scores.get))
        available.remove(i)
        e = pool[i]
        sweep = run([e["design"]], remaining, seed+len(steps), incoherent=scenario=="incoherent")
        if sweep["status"] != "completed" or sweep["spent"] != EVENTS:
            raise RuntimeError("acquisition denied")
        remaining -= sweep["spent"]
        counts = sweep["observations"][0]["counts"]
        if scenario == "stuck":
            counts = [EVENTS] + [0]*(len(counts)-1)
        prior = weights
        weights, gaps, limit = update(e["predictions"], prior, counts)
        steps.append(dict(choice=i, gains=scores, prior=prior, weights=weights, gaps=gaps,
                          threshold=limit, counts=counts, sweep=sweep))
    outcome = ("All rejected" if not weights else next(iter(weights)) if len(weights)==1
               else "Inconclusive")
    return dict(scenario=scenario, outcome=outcome, remaining=remaining, steps=steps)


def discover(path=ROOT/"proposals.json", seed=42):
    raw = path.read_bytes()
    if len(raw) > 16384:
        raise ValueError("proposal file too large")
    spec = json.loads(raw, object_pairs_hook=unique)
    pool = proposals(spec)
    return dict(origin="synthetic", seed=seed, alpha=ALPHA, models=MODELS, proposals=spec,
                sha256=hashlib.sha256(raw).hexdigest(), pool=pool,
                studies=[study(pool, name, seed) for name in ("coherent", "incoherent", "stuck")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--grid", type=Path, default=ROOT/"proposals.json")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(discover(args.grid, args.seed), allow_nan=False))
