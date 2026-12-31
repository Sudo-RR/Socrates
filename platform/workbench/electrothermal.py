"""One-way ngspice to preCICE transfer through a grounded load."""
import json
import math
import sys

from circuit import run
from composition import execute


def powers(samples, resistance):
    # Hold the first sample back to zero, then interpolate voltage linearly.
    last, v = 0., samples[0][1]
    energy = [0.] * 10
    for t, w in samples:
        if not last <= t <= 1 or not math.isfinite(w):
            raise ValueError("Invalid waveform")
        for i in range(10):
            a, b = max(last, i/10), min(t, (i+1)/10)
            if b <= a:
                continue
            u = v + (w-v)*((a-last)/(t-last))
            z = v + (w-v)*((b-last)/(t-last))
            energy[i] += (b-a)*(u*u+u*z+z*z)/(3*resistance)
        last, v = t, w
    if last != 1:
        raise ValueError("Expected a complete second")
    return [e*10 for e in energy]


def transfer(spec):
    probe = spec["probe"]
    loads = [p for p in spec["parts"] if p["kind"] == "R" and {p["a"],p["b"]} == {0,probe}]
    if len(loads) != 1 or spec["seconds"] != 1:
        raise ValueError("Use 1 s and exactly one resistor between probe and ground")
    circuit = run(spec)
    resistance = loads[0]["value"]
    power = powers(circuit["samples"], resistance)
    if any(not 0 <= p <= 20 for p in power):
        raise ValueError("Mean power exceeds 20 W adapter limit")
    # Equivalent 5 ohm load maps the interval means into the contract's 0–10 V domain.
    kinds = ["voltage_schedule", "scheduled_heater", "scheduled_body", "temperature_probe"]
    ids = "vhbp"
    graph = dict(format="lab.experiment/1", nodes={i:dict(component=k) for i,k in zip(ids,kinds)},
                 edges=[{"from":a,"to":b,"input":q,"output":q}
                        for a,b,q in zip(ids,ids[1:],["voltage","power","rise"])])
    plan = dict(graph=graph, parameters=dict(v=dict(volts=[math.sqrt(5*p) for p in power]),
                                            h=dict(resistance=5), b={}, p={}))
    result = execute(plan)
    rise = result["traces"]["p"]["samples"][-1][1]
    if not math.isclose(rise, sum(power)/100, abs_tol=1e-8):
        raise ValueError("Transferred energy mismatch")
    return dict(circuit=circuit, resistance_ohm=resistance, mean_W=power, equivalent_plan=plan,
                thermal=result, rise_K=rise, origin="synthetic", verification="unverified")


if __name__ == "__main__":
    print(json.dumps(transfer(json.load(sys.stdin)), allow_nan=False))
