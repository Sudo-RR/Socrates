"""Bounded batch composition. No uploaded code or hardware access."""
import json
import math
import subprocess
import tempfile
import os
from pathlib import Path
from engines import run

ROOT = Path(__file__).resolve().parent
VALIDATOR = ROOT.parent / "sim/target/release/experiment-contract"

def execute(spec, validator=VALIDATOR, solve=run):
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
    domains = {"voltage_source": ("voltage", 0, 10),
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
        elif p:
            raise ValueError("Unexpected parameters")
        if kind == "rc_response" and nodes[incoming[node,"drive"]]["component"] != "voltage_source":
            raise ValueError("RC adapter requires a constant voltage source")
    # Resolve constant electrical-to-thermal transfers before any solver runs.
    for node in order:
        kind = nodes[node]["component"]
        if kind in ("voltage_source", "heater"):
            values[node] = next(iter(params[node].values()))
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
        if kind == "resistive_heater":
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
