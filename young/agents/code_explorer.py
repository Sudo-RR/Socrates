"""Computational probe: write analysis code, run it isolated, return observables.

Two sources of probe code, always labelled:
  template  a fixed analysis written in this file (no model involved);
  live      code written by a language model at run time (agents/live.py),
            only with SOCRATES_LIVE=1 and the user's provider key.
Recorded sources replay byte-for-byte through the same sandbox.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import numpy

WORKER = Path(__file__).resolve().with_name("probe_worker.py")
SITE = str(Path(numpy.__file__).resolve().parent.parent)

TEMPLATE = '''
x, y, dark = data["x"], data["y"], data["dark"]
meta = data["meta"]
scale = meta["wavelength_nm"]*meta["distance_mm"]
level = float(dark.mean()) if len(dark) else float(np.min(y))
s = y - level
order = np.argsort(x)
x, s = x[order], s[order]
# Periodogram for uneven sampling, in units u = f*lambda*L/d (u = 1: two-slit fringe).
# Search from above the envelope band up to 90% of the Nyquist limit of the scan.
spacing = float(np.median(np.diff(x))) if len(x) > 2 else 1.
top_u = min(4.5, 0.9*scale/(2*max(spacing, 1e-9)*meta["separation_um"]))
u = np.arange(0.3, max(top_u, 0.31), 0.01)
f = u*meta["separation_um"]/scale
c = s - s.mean()
power = np.abs(np.exp(-2j*np.pi*np.outer(f, x)) @ c)**2/len(x)
floor = float(np.median(power)) + 1e-12
peak = int(np.argmax(power))
proposals = []
if power[peak] > 20*floor:
    multiple = int(round(2*u[peak]))
    if 1 <= multiple <= 4:
        proposals.append(dict(function="cos", multiple=multiple, length="d", role="term"))
# Envelope: where the running maximum of |s| first falls below 15% of its peak.
mag = np.abs(s)
top = float(mag.max()) if len(mag) else 0.
observables = dict(level_adu=level, dominant_u=float(u[peak]),
                   power_ratio=float(power[peak]/floor))
if top > 0:
    centre = np.abs(x)
    inner = mag[centre <= np.percentile(centre, 25)]
    outer = mag[centre >= np.percentile(centre, 75)]
    ratio = float(outer.max()/max(inner.max(), 1e-12)) if len(outer) and len(inner) else 1.
    observables["outer_to_inner"] = ratio
    if ratio < 0.5:
        edge = float(np.percentile(centre, 75))
        multiple = max(1, min(4, int(round(scale/(meta["slit_um"]*max(edge, 1.))))))
        proposals.append(dict(function="sinc2", multiple=multiple, length="a", role="envelope"))
result = dict(observables=observables, proposals=proposals)
'''


def execute(data, source, timeout=10):
    """Run source on data in the isolated worker. Never raises on probe failure."""
    record = dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                  python=sys.version.split()[0], numpy=numpy.__version__,
                  isolation="subprocess, seccomp allowlist, rlimits, no env", status="failed")
    try:
        payload = json.dumps(dict(source=source, data=data), allow_nan=False).encode()
    except (TypeError, ValueError):
        return dict(record, error="unserialisable input")
    if len(payload) >= 1 << 20 or len(source) > 16384:
        return dict(record, error="input too large")
    try:
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(WORKER), SITE],
                              input=payload, capture_output=True, cwd="/", timeout=timeout,
                              env=dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"),
                              close_fds=True)
        record.update(stderr=proc.stderr.decode(errors="replace")[:400], code=proc.returncode)
        if proc.returncode == 0:
            result = json.loads(proc.stdout)
            record.update(status="ok", result=result)
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        record["error"] = type(exc).__name__
    return record


def proposals(record):
    """Validated factor proposals (function, multiple, length, role) from a probe."""
    out = []
    if record.get("status") != "ok":
        return out
    for p in record["result"].get("proposals", [])[:6]:
        if (type(p) is dict and p.get("function") in ("cos", "sinc2", "gauss")
                and type(p.get("multiple")) is int and 1 <= p["multiple"] <= 4
                and p.get("length") in ("a", "d") and p.get("role") in ("term", "envelope")):
            out.append(p)
    return out


def probe(data, live=None):
    """live: optional callable(data) -> (source, transcript). Else the template."""
    if live is None:
        record = execute(data, TEMPLATE)
        record.update(mode="template", source=TEMPLATE)
        return record
    source, transcript = live(data)
    record = execute(data, source)
    record.update(mode="live", source=source, transcript=transcript)
    return record


def replay(record, data):
    """Re-run a recorded source; the outputs must match exactly."""
    again = execute(data, record["source"])
    return again.get("result") == record.get("result") and again["status"] == record["status"]


def live_enabled():
    return os.environ.get("SOCRATES_LIVE") == "1"


def summarise(x, y, dark, meta):
    def clean(v):
        return [float(t) for t in v if math.isfinite(float(t))]
    return dict(x=clean(x), y=clean(y), dark=clean(dark), meta=meta)
