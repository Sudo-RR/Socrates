"""Recorded source synthesis and isolated execution. No network provider."""
import json
import math
import subprocess
import sys
from pathlib import Path


def generate(size):
    # Generate a finite Fourier scan with a data-length dependent search band.
    return f"""n = len(y)
avg = sum(y)/n
power = [sum((y[j]-avg)*cos(6.283185307179586*i*j/n) for j in range(n))*sum((y[j]-avg)*cos(6.283185307179586*i*j/n) for j in range(n)) + sum((y[j]-avg)*sin(6.283185307179586*i*j/n) for j in range(n))*sum((y[j]-avg)*sin(6.283185307179586*i*j/n) for j in range(n)) for i in range(1,{size//2+1})]
result = power
"""


def execute(y, source):
    if (not 4 <= len(y) <= 512 or not all(type(v) in (float, int) and math.isfinite(v) for v in y)
            or type(source) is not str or len(source) > 8192):
        raise ValueError("probe input")
    record = dict(source=source, y=list(y), python=sys.version.split()[0],
                  isolation="Linux seccomp allowlist", status="failed")
    payload = json.dumps(dict(source=source, y=list(y)), allow_nan=False).encode()
    if len(payload) >= 65536:
        raise ValueError("payload")
    try:
        proc = subprocess.run([sys.executable, "-I", "-S", "-B",
                               str(Path(__file__).resolve().with_name("probe_worker.py"))],
                              input=payload, capture_output=True, cwd="/", env={}, timeout=3,
                              close_fds=True)
        record.update(stdout=proc.stdout.decode(), stderr=proc.stderr.decode(), code=proc.returncode)
        if not proc.returncode:
            result = json.loads(proc.stdout)
            if (type(result) is list and len(result) == len(y)//2 and
                    all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in result)):
                record.update(status="ok", result=result)
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        record["error"] = type(exc).__name__
    return record


def replay(y):
    record = execute(y, generate(len(y)))
    record["mode"] = "deterministic synthesis"
    if record["status"] == "ok":
        power = record["result"]
        if max(power) > 0:
            record["proposal"] = dict(term="cos", cycles_per_window=1+power.index(max(power)))
    return record
