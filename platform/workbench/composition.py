"""Bounded batch composition. No uploaded code or hardware access."""
import json
import math
import subprocess
import tempfile
import os
from pathlib import Path
from engines import run, coupling

ROOT = Path(__file__).resolve().parent
VALIDATOR = ROOT.parent / "sim/target/release/experiment-contract"

def execute(spec, validator=VALIDATOR, solve=run, solve_schedule=coupling):
    if set(spec) != {"graph", "parameters"}:
        raise ValueError("Expected graph and parameters")
    graph, params = spec["graph"], spec["parameters"]
    checked = subprocess.run([validator], input=json.dumps(graph), text=True,
                             capture_output=True, timeout=5, check=True)
    order = json.loads(checked.stdout)["order"]
    if len(order) > 16 or set(params) != set(order):
        raise ValueError("Expected parameters for every node; maximum 16 nodes")
    nodes = graph["nodes"]
    incoming = {(e["to"], e["input"]): e["from"] for e in graph["edges"]}
    values, traces = {}, {}
    # Preflight every parameter before invoking any solver.
    domains = {"rms_heater": ("resistance", .1, 100),
               "expanding_mirror": ("m_per_K", 1e-12, .001),
               "fringe_detector": ("wavelength_nm", 100, 10000),
               "voltage_source": ("voltage", 0, 10),
               "heater": ("power", 1, 20),
               "resistive_heater": ("resistance", .1, 100),
               "rc_response": ("tau", .05, 2)}
    for node in order:
        kind = nodes[node]["component"]
        p = params[node]
        if not isinstance(p, dict):
            raise ValueError("Expected parameter object")
        if kind in domains:
            key, lo, hi = domains[kind]
            if set(p) != {key} or type(p[key]) not in (float, int) or not math.isfinite(p[key]) or not lo <= p[key] <= hi:
                raise ValueError("Invalid parameter for " + node)
        elif kind == "voltage_schedule":
            v = p.get("volts")
            if set(p) != {"volts"} or not isinstance(v,list) or len(v)!=10 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0 <= x <= 10 for x in v):
                raise ValueError("Expected ten voltage samples")
        elif kind == "scheduled_heater":
            resistance=p.get("resistance")
            if set(p)!={"resistance"} or type(resistance) not in (int,float) or not math.isfinite(resistance) or not .1 <= resistance <= 100:
                raise ValueError("Invalid resistance")
        elif p:
            raise ValueError("Unexpected parameters")
        if kind == "rms_heater" and nodes[incoming[node,"drive"]]["component"] != "rc_response":
            raise ValueError("RMS transfer requires an RC waveform")
        if kind == "rc_response" and nodes[incoming[node,"drive"]]["component"] != "voltage_source":
            raise ValueError("RC adapter requires a constant voltage source")
    # Resolve constant electrical-to-thermal transfers before any solver runs.
    for node in order:
        kind = nodes[node]["component"]
        if kind in ("voltage_source", "heater"):
            values[node] = next(iter(params[node].values()))
        elif kind == "voltage_schedule":
            values[node] = params[node]["volts"]
        elif kind == "scheduled_heater":
            powers = [v*v/params[node]["resistance"] for v in values[incoming[node,"voltage"]]]
            if any(p>20 for p in powers):
                raise ValueError("Power schedule exceeds adapter domain")
            values[node]=powers
        elif kind == "resistive_heater":
            source = incoming[node, "voltage"]
            if nodes[source]["component"] != "voltage_source":
                raise ValueError("Resistive heater requires constant voltage")
            power = values[source] ** 2 / params[node]["resistance"]
            if not 1 <= power <= 20:
                raise ValueError("Dissipated power outside thermal adapter domain")
            values[node] = power
    for node in order:
        kind = nodes[node]["component"]
        p = params[node]
        if kind in ("resistive_heater","voltage_schedule","scheduled_heater"):
            continue
        if kind == "rms_heater":
            from electrothermal import powers
            samples = traces[incoming[node,"drive"]]["samples"]
            schedule = powers(samples,p["resistance"])
            if any(not 0 <= value <= 20 for value in schedule):
                raise ValueError("RMS power exceeds thermal adapter limit")
            values[node] = schedule
            continue
        if kind in ("expanding_mirror","fringe_detector"):
            mirror = kind == "expanding_mirror"
            src = incoming[node, "rise" if mirror else "motion"]
            def convert(x):
                if mirror:
                    return x*p["m_per_K"]
                return math.cos(math.tau*x/(p["wavelength_nm"]*1e-9))**2
            traces[node] = dict(engine="reference",unit="m" if mirror else "1",
                                samples=[[t,convert(v)] for t,v in traces[src]["samples"]])
            continue
        if kind == "scheduled_body":
            power=values[incoming[node,"power"]]
            with tempfile.TemporaryDirectory() as tmp:
                old=os.getcwd()
                try:
                    os.chdir(tmp)
                    samples=solve_schedule(power)
                finally:
                    os.chdir(old)
            expected=0.
            if len(samples)!=11:
                raise ValueError("Unexpected coupling sample count")
            for i,(t,rise) in enumerate(samples):
                if i: expected += power[i-1]*.1/10
                if not math.isfinite(t) or not math.isfinite(rise) or abs(t-i*.1)>1e-8 or abs(rise-expected)>1e-8:
                    raise ValueError("Energy accounting mismatch")
            traces[node]={"engine":"precice","samples":samples,"unit":"K","input_energy_J":sum(power)*.1}
            continue
        if kind in ("voltage_source", "heater"):
            values[node] = next(iter(p.values()))
        elif kind in ("rc_response", "thermal_body"):
            source = incoming[node, "drive" if kind == "rc_response" else "power"]
            drive = values[source]
            engine = "ngspice" if kind == "rc_response" else "precice"
            with tempfile.TemporaryDirectory() as tmp:
                old = os.getcwd()
                try:
                    os.chdir(tmp)
                    result = solve(engine, p["tau"] if kind == "rc_response" else drive)
                finally:
                    os.chdir(old)
            samples = result["samples"]
            if kind == "rc_response":
                samples = [[t, v*drive] for t,v in samples]
            if not samples or any(not math.isfinite(t) or not math.isfinite(v) for t,v in samples):
                raise ValueError("Invalid solver output")
            traces[node] = {"engine": engine, "samples": samples, "unit": "V" if kind == "rc_response" else "K"}
        elif kind == "temperature_probe":
            traces[node] = dict(traces[incoming[node,"rise"]])
        else:
            raise ValueError("Unsupported component")
    return {"order":order,"constants":values,"traces":traces,"origin":"synthetic","verification":"unverified"}

if __name__ == "__main__":
    import sys
    raw = sys.stdin.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("Input too large")
    print(json.dumps(execute(json.loads(raw)), allow_nan=False))
