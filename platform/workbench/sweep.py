"""Bounded final-value studies over the local Rust signal kernel."""
from copy import deepcopy
from math import isfinite


def number(x):
    if type(x) not in (int, float) or not -1e100 <= x <= 1e100:
        raise ValueError("Expected bounded finite number")
    return x


def search(spec, simulate):
    if spec["format"] != "lab.sweep/1":
        raise ValueError("Unknown study format")
    project = deepcopy(spec["project"])
    params = project["nodes"][spec["node"]]["parameters"]
    key, probe = spec["parameter"], spec["probe"]
    if key not in params or probe not in project["nodes"]:
        raise ValueError("Unknown parameter or probe")
    values = spec["values"]
    if not isinstance(values, list) or not 2 <= len(values) <= 16:
        raise ValueError("Choose 2 to 16 distinct settings")
    grid = sorted(set(map(number, values)))
    if len(grid) != len(values):
        raise ValueError("Duplicate settings")
    target, tolerance = number(spec["target"]), number(spec["tolerance"])
    steps, dt = number(project["steps"]), number(project["dt_s"])
    method = spec.get("method", "grid")
    if method == "pairs":
        return pairs(spec, simulate, grid, project, steps)
    if method not in ("grid", "bisect") or (method == "bisect" and len(grid) != 2):
        raise ValueError("Bisection requires two endpoint settings")
    budget = 16 if method == "bisect" else len(grid)
    if tolerance < 0 or type(steps) is not int or not 1 <= steps <= 50000 or (
            budget * len(project["nodes"]) * (3 * steps + 2) > 500000):
        raise ValueError("Invalid acceptance band or study exceeds sample budget")
    rows = []
    def evaluate(x):
        params[key] = x
        def measure(factor):
            trace = simulate(dict(project, steps=steps*factor, dt_s=dt/factor))
            return trace["samples"][probe][-1], trace["bindings"][probe]["output"]
        coarse, unit = measure(1)
        fine, _ = measure(2)
        error = abs(fine-target)
        rows.append(dict(value=x, final=fine, coarse=coarse, step_delta=abs(fine-coarse),
                         target_error=error, accepted=error <= tolerance, secant=None))
        return unit

    for x in grid:
        unit = evaluate(x)
    reason = "grid complete"
    if method == "bisect":
        left, right = rows
        while True:
            if any(r["accepted"] for r in rows):
                reason = "target reached"
                break
            if (left["final"] < target) == (right["final"] < target):
                reason = "target not bracketed"
                break
            if len(rows) == budget:
                reason = "evaluation limit"
                break
            mid = (left["value"] + right["value"]) / 2
            if not left["value"] < mid < right["value"]:
                reason = "precision limit"
                break
            evaluate(mid)
            if (left["final"] < target) == (rows[-1]["final"] < target):
                left = rows[-1]
            else:
                right = rows[-1]
    sequence = [r["value"] for r in rows]
    rows.sort(key=lambda r: r["value"])
    for a, b in zip(rows, rows[1:]):
        b["secant"] = (b["final"]-a["final"])/(b["value"]-a["value"])
        if not isfinite(b["secant"]):
            raise ValueError("Nonfinite sensitivity")
    return dict(spec=spec, unit=unit, rows=rows, best=min(rows, key=lambda r: r["target_error"]),
                sequence=sequence, stop=reason, origin="synthetic", verification="unverified")


def pairs(spec, simulate, grid, project, steps):
    axis = spec["second"]
    node, key = axis["node"], axis["parameter"]
    if (node, key) == (spec["node"], spec["parameter"]):
        raise ValueError("Select two different parameters")
    params = project["nodes"][node]["parameters"]
    values = axis["values"]
    if key not in params or not isinstance(values, list) or not 2 <= len(values) <= 8:
        raise ValueError("Choose 2–8 secondary settings")
    other = sorted(set(map(number, values)))
    count = len(grid)*len(other)
    if len(other) != len(values) or count > 16 or count*len(project["nodes"])*(3*steps+2) > 500000:
        raise ValueError("Use distinct settings and at most 16 pairs within the sample budget")
    rows = []
    for y in other:
        params[key] = y
        study = search(dict(spec, method="grid", project=project), simulate)
        rows.extend(dict(r, second=y) for r in study["rows"])
    return dict(spec=spec, unit=study["unit"], rows=rows,
                sequence=[[r["value"], r["second"]] for r in rows],
                best=min(rows, key=lambda r: r["target_error"]), stop="pair grid complete",
                origin="synthetic", verification="unverified")


def sweep(spec, simulate):
    claim = spec.get("hypothesis", "none")
    if claim == "none":
        return search(spec, simulate)
    if claim not in ("increasing", "decreasing", "constant"):
        raise ValueError("Unknown trend hypothesis")
    margin = number(spec["margin"])
    if margin < 0:
        raise ValueError("Use a nonnegative absolute margin")
    result = search(spec, simulate)
    checks = []
    for a, b in zip(result["rows"], result["rows"][1:]):
        if a.get("second") != b.get("second"):
            continue
        changes = [b[k]-a[k] for k in ("coarse", "final")]
        if claim == "constant":
            passes = [abs(d) <= margin for d in changes]
        else:
            sign = 1 if claim == "increasing" else -1
            passes = [sign*d > margin for d in changes]
        verdict = "supported" if all(passes) else "inconclusive" if any(passes) else "contradicted"
        checks.append(dict(interval=[a["value"], b["value"]], second=a.get("second"),
                           coarse_delta=changes[0], refined_delta=changes[1], verdict=verdict))
    statuses = {c["verdict"] for c in checks}
    verdict = ("contradicted" if "contradicted" in statuses else
               "supported" if statuses == {"supported"} else "inconclusive")
    result["hypothesis"] = dict(claim=claim, margin=margin, verdict=verdict, checks=checks)
    return result
