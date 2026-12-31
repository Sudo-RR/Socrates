"""Bounded final-value studies over the local Rust signal kernel."""
from copy import deepcopy
from math import isfinite


def number(x):
    if type(x) not in (int, float) or not -1e100 <= x <= 1e100:
        raise ValueError("Expected bounded finite number")
    return x


def sweep(spec, simulate):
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
    if tolerance < 0 or type(steps) is not int or not 1 <= steps <= 50000 or (
            len(grid) * len(project["nodes"]) * (3 * steps + 2) > 500000):
        raise ValueError("Invalid acceptance band or study exceeds sample budget")
    rows = []
    for x in grid:
        params[key] = x
        def measure(factor):
            trace = simulate(dict(project, steps=steps*factor, dt_s=dt/factor))
            return trace["samples"][probe][-1], trace["bindings"][probe]["output"]
        coarse, unit = measure(1)
        fine, _ = measure(2)
        error = abs(fine-target)
        slope = (fine-rows[-1]["final"])/(x-rows[-1]["value"]) if rows else None
        if slope is not None and not isfinite(slope):
            raise ValueError("Nonfinite sensitivity")
        rows.append(dict(value=x, final=fine, coarse=coarse, step_delta=abs(fine-coarse),
                         target_error=error, accepted=error <= tolerance, secant=slope))
    return dict(spec=spec, unit=unit, rows=rows, best=min(rows, key=lambda r: r["target_error"]),
                origin="synthetic", verification="unverified")
