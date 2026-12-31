"""Synthetic heated-mirror benchmark. Run from the workbench directory."""
import base64
import json
import math
import os
from pathlib import Path
import platform
import tempfile

ROOT = Path(__file__).resolve().parent
LIMITS = dict(voltage_V=.002, rise_K=.0001, motion_m=1e-10, fraction=.002)


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")


def plan(volts, length):
    stages = [
        ("source", "voltage_source", dict(voltage=volts)),
        ("filter", "rc_response", dict(tau=.25)),
        ("load", "rms_heater", dict(resistance=5)),
        ("body", "scheduled_body", {}),
        ("mirror", "expanding_mirror", dict(m_per_K=length*1e-5)),
        ("sensor", "fringe_detector", dict(wavelength_nm=532))]
    ports = [("voltage","drive"), ("voltage","drive"), ("power","power"),
             ("rise","rise"), ("motion","motion")]
    edges = [{"from":a[0],"to":b[0],"output":out,"input":port}
             for a,b,(out,port) in zip(stages, stages[1:], ports)]
    return dict(graph=dict(format="lab.experiment/1", edges=edges,
                           nodes={n:dict(component=c) for n,c,_ in stages}),
                parameters={n:p for n,_,p in stages})


def predict(t, volts):
    # Independent nominal fixture. Integrate V²/R, then use the double-angle identity.
    energy = volts**2/5*(t + .5*math.expm1(-4*t) - .125*math.expm1(-8*t))
    rise = energy/10
    x = 1e-6*rise
    return dict(voltage_V=volts*(1-math.exp(-4*t)), rise_K=rise,
                motion_m=x, fraction=(1+math.cos(4*math.pi*x/532e-9))/2)


def evaluate(traces, volts):
    peaks = {}
    for name, key in zip(("filter","body","mirror","sensor"), LIMITS):
        samples = traces[name]["samples"]
        times = [t for t,_ in samples]
        if (not times or abs(times[-1]-1) > 1e-10 or times[0] < 0 or
                any(a >= b for a,b in zip(times,times[1:])) or
                any(not math.isfinite(t) or not math.isfinite(y) for t,y in samples)):
            raise ValueError("Invalid trace "+name)
        if name == "filter":
            if times[0] > .002 or max(b-a for a,b in zip(times,times[1:])) > .002:
                raise ValueError("Sparse RC trace")
        elif len(times)!=11 or any(abs(t-i/10)>1e-8 for i,t in enumerate(times)):
            raise ValueError("Invalid coupling grid")
        peaks[key] = max(abs(v-predict(t,volts)[key]) for t,v in samples)
    return dict(volts=volts, expected=predict(1,volts), peak_errors=peaks,
                passed=all(peaks[k]<=limit for k,limit in LIMITS.items()))


def campaign(out):
    import circuit
    from composition import execute
    from worker import study
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    part = json.loads((ROOT/"part.json").read_text())
    save(out/"part.json", part)
    with tempfile.TemporaryDirectory() as tmp:
        old = Path.cwd()
        try:
            os.chdir(tmp)
            mesh = study(part,"mesh")
        finally:
            os.chdir(old)
    for name, data in mesh["files"].items():
        (out/name).write_bytes(base64.b64decode(data))
    xs = [p[0] for p in mesh["surface"]["points"]]
    length = max(xs)-min(xs)
    if abs(length-.1)>1e-8 or abs(mesh["volume_m3"]-4e-5)>1e-11:
        raise ValueError("Unexpected CAD dimensions")
    spec = dict(format="lab.circuit/1", seconds=1, probe=2, parts=[
        dict(kind="V",a=1,b=0,value=1), dict(kind="R",a=1,b=2,value=1000),
        dict(kind="C",a=2,b=0,value=.00025)])
    save(out/"unit-circuit.json", spec)

    def solve(engine, tau):
        if engine!="ngspice" or tau != .25:
            raise ValueError("Unexpected adapter")
        response = circuit.run(spec)
        (out/"unit.cir").write_text(response["deck"])
        return response

    runs = []
    for volts in (0,2,4,6,8):
        design = plan(volts,length)
        save(out/f"{volts}V-plan.json", design)
        result = execute(design, solve=solve)
        save(out/f"{volts}V-traces.json", result)
        runs.append(evaluate(result["traces"], volts))
    summary = dict(origin="synthetic", verification="unverified", length_m=length,
                   volume_m3=mesh["volume_m3"], nodes=mesh["nodes"], limits=LIMITS,
                   revision=os.getenv("GITHUB_SHA","local"), python=platform.python_version(),
                   runs=runs, passed=all(r["passed"] for r in runs))
    save(out/"report.json", summary)
    print(json.dumps(summary,indent=2))
    if not summary["passed"]:
        raise SystemExit("Analytic tolerance exceeded")


if __name__ == "__main__":
    import sys
    campaign(Path(sys.argv[1]))
