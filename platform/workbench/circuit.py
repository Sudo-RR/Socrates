"""Compile bounded numeric circuit descriptions, never user netlist text."""
import json
import math
import subprocess
import sys
from pathlib import Path


def net(n):
    if type(n) is not int or not 0 <= n <= 32:
        raise ValueError("Use net numbers 0–32")
    return f"n{n}" if n else "0"


def compile_deck(spec):
    parts = spec["parts"]
    if spec["format"] != "lab.circuit/1" or not isinstance(parts, list) or not 1 <= len(parts) <= 32:
        raise ValueError("Expected 1–32 parts")
    lines = ["PDL transient"]
    connected = {"0"}
    edges = []
    for i, part in enumerate(parts, 1):
        kind, value = part["kind"], part["value"]
        a, b = net(part["a"]), net(part["b"])
        lo, hi = {"V": (-1000, 1000), "R": (1e-3, 1e9), "C": (1e-12, 1)}[kind]
        if a == b or type(value) not in (float, int) or not lo <= value <= hi:
            raise ValueError(f"Check terminals and SI value of {kind}{i}")
        edges.append({a, b})
        suffix = " IC=0" if kind == "C" else ""
        lines.append(f"{kind}{i} {a} {b} {value}{suffix}")
    for _ in parts:
        for edge in edges:
            if edge & connected:
                connected.update(edge)
    probe = net(spec["probe"])
    end = spec["seconds"]
    if probe == "0" or probe not in connected or any(edge-connected for edge in edges):
        raise ValueError("Ground all networks and select a connected nonzero probe")
    if type(end) not in (int, float) or not 1e-6 <= end <= 100:
        raise ValueError("Duration must be 1 µs to 100 s")
    lines.extend([".control", f"tran {end/1000} {end} uic", f"wrdata scope.txt v({probe})",
                  "quit", ".endc", ".end", ""])
    return "\n".join(lines)


def run(spec):
    deck = compile_deck(spec)
    Path("scope.txt").unlink(missing_ok=True)
    Path("lab.cir").write_text(deck)
    subprocess.run(["ngspice", "-b", "lab.cir"], check=True, timeout=15, stdout=subprocess.DEVNULL)
    samples = []
    with open("scope.txt") as stream:
        for line in stream:
            t, v = map(float, line.split())
            if len(samples) >= 50000 or not math.isfinite(t) or not math.isfinite(v):
                raise ValueError("Invalid scope data")
            samples.append([t, v])
    if not samples or not math.isclose(samples[-1][0], spec["seconds"], rel_tol=1e-7):
        raise ValueError("Transient did not reach stop time")
    return dict(spec=spec, deck=deck, samples=samples, origin="synthetic", verification="unverified")


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin)), allow_nan=False))
