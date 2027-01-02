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
        out, err, code = _bounded_run([sys.executable, "-I", "-S", "-B", str(WORKER), SITE],
                                      payload, timeout)
        record.update(stderr=err.decode(errors="replace")[:400], code=code)
        if code == 0:
            result = json.loads(out)
            problem = malformed(result)
            if problem:
                record["error"] = f"malformed result: {problem}"
            else:
                record.update(status="ok", result=result)
    except (OSError, subprocess.TimeoutExpired, ValueError, OutputLimit) as exc:
        record["error"] = type(exc).__name__
    return record


OUTPUT_LIMIT = 64 << 10   # bytes kept from the worker's stdout; more kills it
ERROR_LIMIT = 4 << 10


class OutputLimit(RuntimeError):
    pass


def _bounded_run(argv, payload, timeout):
    """Run the worker and read at most OUTPUT_LIMIT / ERROR_LIMIT bytes.
    The parent never buffers more than that, whatever the worker writes."""
    import selectors
    import time
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, cwd="/", close_fds=True,
                            env=dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"))
    try:
        proc.stdin.write(payload)
        proc.stdin.close()
        buffers = {proc.stdout: bytearray(), proc.stderr: bytearray()}
        limits = {proc.stdout: OUTPUT_LIMIT, proc.stderr: ERROR_LIMIT}
        sel = selectors.DefaultSelector()
        for stream in buffers:
            sel.register(stream, selectors.EVENT_READ)
        deadline = time.monotonic() + timeout
        while sel.get_map():
            left = deadline - time.monotonic()
            if left <= 0:
                raise subprocess.TimeoutExpired(argv, timeout)
            for key, _ in sel.select(left):
                chunk = os.read(key.fileobj.fileno(), 8192)
                if not chunk:
                    sel.unregister(key.fileobj)
                    continue
                buffers[key.fileobj] += chunk
                if len(buffers[key.fileobj]) > limits[key.fileobj]:
                    raise OutputLimit("worker output exceeded its limit")
        code = proc.wait(timeout=max(.1, deadline - time.monotonic()))
        return bytes(buffers[proc.stdout]), bytes(buffers[proc.stderr]), code
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for stream in (proc.stdout, proc.stderr):
            stream.close()


def malformed(result):
    """Full structure check of a probe result; returns a reason or None."""
    if type(result) is not dict or not set(result) <= {"observables", "proposals"}:
        return "result must be {observables, proposals}"
    obs = result.get("observables", {})
    if type(obs) is not dict or len(obs) > 32 or not all(
            type(k) is str and type(v) in (int, float) and math.isfinite(v) for k, v in obs.items()):
        return "observables must map names to finite numbers"
    props = result.get("proposals", [])
    if type(props) is not list or len(props) > 6 or not all(type(p) is dict for p in props):
        return "proposals must be a short list of objects"
    return None


def proposals(record):
    """Validated factor proposals (function, multiple, length, role) from a probe."""
    out = []
    result = record.get("result")
    if record.get("status") != "ok" or malformed(result):
        return out
    for p in result.get("proposals", [])[:6]:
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
