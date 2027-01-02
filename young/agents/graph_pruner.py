"""Exhaustive small linear-optics catalogue, then deletion sensitivity."""
from dataclasses import dataclass, asdict
from itertools import combinations
from math import radians, cos, sin, sqrt


@dataclass(frozen=True)
class Element:
    port: str
    kind: str
    degrees: float

    def __post_init__(self):
        if (self.port not in ("L", "R", "out") or self.kind not in
                ("linear", "half-wave", "splitter") or not 0 <= self.degrees <= 180):
            raise ValueError("invalid component")


def apply(e, field):
    x, y = field
    t = radians(e.degrees)
    if e.kind == "splitter":
        return x/sqrt(2), y/sqrt(2)  # unused output dumped
    if e.kind == "half-wave":
        return cos(2*t)*x+sin(2*t)*y, sin(2*t)*x-cos(2*t)*y
    u, v = cos(t), sin(t)
    return (x*u+y*v)*u, (x*u+y*v)*v


def measure(graph, analyse):
    fields = dict.fromkeys(("L", "R"), (1/sqrt(2), 1/sqrt(2)))
    for port in ("L", "R"):
        for e in sorted(graph, key=lambda item: item.port == "out"):
            if e.port == port or (e.port == "out" and analyse):
                fields[port] = apply(e, fields[port])
    total = sum(x*x+y*y for x, y in fields.values())
    overlap = sum(x*y for x, y in zip(*fields.values()))
    return dict(contrast=2*abs(overlap)/total if total > 1e-12 else 0., throughput=total/2)


def assess(graph):
    before, after = measure(graph, False), measure(graph, True)
    ok = (before["contrast"] < .01 and after["contrast"] > .99 and
          after["throughput"] >= .2 and before["throughput"] >= .4)
    return dict(marked=before, selected=after, feasible=ok)


def prune(graph):
    if not 1 <= len(graph) <= 14 or len(set(graph)) != len(graph):
        raise ValueError("invalid catalogue")
    trials = []
    for size in range(len(graph)+1):
        for ids in combinations(range(len(graph)), size):
            trial = assess([graph[i] for i in ids])
            trials.append(dict(ids=ids, **trial))
        valid = [r for r in trials if r["feasible"]]
        if valid:
            break
    if not valid:
        raise ValueError("no feasible subset")
    best = max(valid, key=lambda r: r["selected"]["throughput"])
    current, steps = list(range(len(graph))), []
    for i in reversed(range(len(graph))):
        if i in best["ids"]:
            continue
        current.remove(i)
        steps.append(dict(removed=i, remaining=current.copy(), **assess([graph[j] for j in current])))
    ports = {}
    for port in ("L", "R", "out"):
        ports[port] = [f"{graph[i].kind} {graph[i].degrees}°" for i in current if graph[i].port == port]
    return dict(catalogue=list(map(asdict, graph)), trials=trials, initial=assess(graph),
                deletions=steps, optimum=best, paths=ports)


def catalogue():
    return [Element(p, "linear", a) for p in ("L", "R", "out") for a in (0, 45, 90)] + [
        Element("L", "splitter", 0), Element("R", "half-wave", 22.5)]


# ---------------------------------------------------------------- weighted relaxation
# Each element acts as w*M + (1-w)*I with inclusion weight w in [0, 1]. We
# optimise the weights, delete the lowest-weight element, re-optimise, and stop
# before the first deletion that breaks feasibility. Every deletion is logged
# with its measured effect. Minimality is claimed only against the exhaustive
# search of the same catalogue, never globally.
import numpy as _np

KINDS = ("linear", "half-wave", "splitter")
ANGLES = (0., 22.5, 45., 67.5, 90., 135.)


def matrix(e):
    t = radians(e.degrees)
    if e.kind == "splitter":
        return _np.eye(2)/sqrt(2)
    if e.kind == "half-wave":
        return _np.array([[cos(2*t), sin(2*t)], [sin(2*t), -cos(2*t)]])
    u = _np.array([cos(t), sin(t)])
    return _np.outer(u, u)


def weighted(graph, weights, analyse):
    fields = {}
    for port in ("L", "R"):
        f = _np.full(2, 1/sqrt(2))
        for e, w in zip(graph, weights):
            if e.port == port:
                f = (w*matrix(e) + (1-w)*_np.eye(2)) @ f
        if analyse:
            for e, w in zip(graph, weights):
                if e.port == "out":
                    f = (w*matrix(e) + (1-w)*_np.eye(2)) @ f
        fields[port] = f
    total = float(sum(f @ f for f in fields.values()))
    overlap = float(fields["L"] @ fields["R"])
    return (2*abs(overlap)/total if total > 1e-12 else 0.), total/2


def objective(graph, weights, sparsity=.05):
    marked, t0 = weighted(graph, weights, False)
    selected, t1 = weighted(graph, weights, True)
    w = _np.asarray(weights, float)
    # Sparsity favours deletion; the w(1-w) term pushes weights to 0 or 1.
    return (marked + (1-selected) + max(0, .4-t0) + max(0, .2-t1)
            + sparsity*float(_np.sum(w)) + sparsity*float(_np.sum(w*(1-w))))


def optimise(graph, weights, rng, steps=300, restarts=4):
    """Coordinate search over weights with random restarts, then local jitter."""
    best_w, best = None, float("inf")
    for r in range(restarts):
        w = _np.array(weights if r == 0 else [rng.random() for _ in weights], float)
        value = objective(graph, w)
        for _ in range(12):
            improved = False
            for i in rng.sample(range(len(w)), len(w)):
                for v in (0., .25, .5, .75, 1.):
                    trial = w.copy()
                    trial[i] = v
                    t = objective(graph, trial)
                    if t < value - 1e-12:
                        w, value, improved = trial, t, True
            if not improved:
                break
        for _ in range(steps//restarts):
            i = rng.randrange(len(w))
            trial = w.copy()
            trial[i] = min(1., max(0., trial[i] + rng.gauss(0, .1)))
            t = objective(graph, trial)
            if t <= value:
                w, value = trial, t
        if value < best:
            best_w, best = w, value
    return best_w, best


def task_loss(graph, weights):
    return objective(graph, weights, sparsity=0.)


def rounded(graph, weights):
    return [e for e, w in zip(graph, weights) if w >= .5]


def relax(graph, seed):
    """Iterative low-weight pruning from an over-complete graph.

    Weights are optimised with a sparsity and integrality penalty. The design
    at any step is the set of elements with weight at least 0.5, judged by the
    exact (unrelaxed) assessment. The lowest-weight element is deleted and the
    rest re-optimised while the rounded design stays feasible."""
    import random
    rng = random.Random(seed)
    current = list(graph)
    for attempt in range(8):
        w, value = optimise(current, [rng.random() for _ in current], rng, steps=600)
        state = assess(rounded(current, w))
        if state["feasible"]:
            break
    trace = [dict(step="initial", size=len(current), objective=value, attempts=attempt+1,
                  weights=w.round(3).tolist(), design_size=len(rounded(current, w)),
                  feasible=state["feasible"])]
    while state["feasible"] and len(current) > 1:
        accepted = False
        # Try the three lowest weights in order; stop when none can go.
        for i in _np.argsort(w, kind="stable")[:3].tolist():
            trial = current[:i] + current[i+1:]
            tw, tv = optimise(trial, _np.delete(w, i), rng)
            check = assess(rounded(trial, tw))
            trace.append(dict(step="delete", removed=asdict(current[i]), weight=float(w[i]),
                              size=len(trial), objective=tv, accepted=check["feasible"],
                              marked_contrast=check["marked"]["contrast"],
                              selected_contrast=check["selected"]["contrast"],
                              throughput=check["selected"]["throughput"]))
            if check["feasible"]:
                current, w, state, accepted = trial, tw, check, True
                break
        if not accepted:
            break
    design = rounded(current, w)
    final = assess(design)
    return dict(final=list(map(asdict, design)), feasible=final["feasible"], assessment=final,
                trace=trace, diagram=diagram(design))


def random_catalogue(seed, size=12):
    import random
    rng = random.Random(seed)
    items = set()
    while len(items) < size:
        items.add(Element(rng.choice(("L", "R", "out")), rng.choice(KINDS), rng.choice(ANGLES)))
    # Always include one realisable marker pair and analyser so a solution exists.
    items |= {Element("L", "linear", 0.), Element("R", "linear", 90.), Element("out", "linear", 45.)}
    out = sorted(items, key=lambda e: (e.port, e.kind, e.degrees))
    rng.shuffle(out)
    return out


def diagram(graph):
    lines = []
    for port, label in (("L", "slit L"), ("R", "slit R")):
        chain = " → ".join(f"{e.kind} {e.degrees:g}°" for e in graph if e.port == port) or "open"
        lines.append(f"source → {label}: {chain} ↘")
    chain = " → ".join(f"{e.kind} {e.degrees:g}°" for e in graph if e.port == "out") or "none"
    lines.append(f"paths recombine → analyser: {chain} → detector")
    return "\n".join(lines)


def manifest_angles(graph):
    """Map a feasible minimal graph onto the manifest's tag/analyser fields, if it fits."""
    by = {p: [e for e in graph if e.port == p] for p in ("L", "R", "out")}
    if any(len(v) != 1 or v[0].kind != "linear" for v in by.values()):
        return None
    left, right, out = (by[p][0].degrees for p in ("L", "R", "out"))
    if left != 0 or right not in (0, 45, 90) or out not in (0, 45, 90):
        return None
    return dict(tag=int(right), analyser=int(out))
