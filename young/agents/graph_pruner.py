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
