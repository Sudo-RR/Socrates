"""Bounded reference experiments. Never run uploaded models or FMUs."""
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def command(*args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=65, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-1400:])
    return r.stdout


def rc(tau, fmi=False):
    Path("Response.mo").write_text(f"""model Response
  output Real v(start=0,fixed=true);
equation
  der(v) = (1-v)/{tau};
end Response;
""")
    action = ('buildModelFMU(Response,version="2.0",fmuType="cs");' if fmi else
              'simulate(Response,stopTime=1,numberOfIntervals=200,outputFormat="csv");')
    Path("run.mos").write_text('loadFile("Response.mo");\n'+action+'\ngetErrorString();\n')
    log = command("omc", "run.mos")
    if fmi:
        from fmpy import simulate_fmu
        if not Path("Response.fmu").exists():
            raise ValueError(log[-1200:])
        result = simulate_fmu("Response.fmu", fmi_type="CoSimulation",
                              stop_time=1., output_interval=.001, output=["v"])
        return [[float(t), float(v)] for t, v in zip(result["time"], result["v"])]
    if not Path("Response_res.csv").exists():
        raise ValueError(log[-1200:])
    with open("Response_res.csv") as f:
        return [[float(row["time"]), float(row["v"])] for row in csv.DictReader(f)]


def spice(tau):
    Path("network.cir").write_text(f"""RC transient
V1 in 0 DC 1
R1 in out 1000
C1 out 0 {tau/1000} IC=0
.control
tran 1m 1 uic
wrdata response.txt v(out)
quit
.endc
.end
""")
    command("ngspice", "-b", "network.cir")
    return [list(map(float, line.split())) for line in Path("response.txt").read_text().splitlines()]


def pulse(index):
    import meep as mp
    trace = []
    sim = mp.Simulation(cell_size=mp.Vector3(0, 0, 16), dimensions=1, resolution=24,
                        boundary_layers=[mp.PML(1)], default_material=mp.Medium(index=index),
                        sources=[mp.Source(mp.GaussianSource(.7, fwidth=.5),
                                           component=mp.Ex, center=mp.Vector3(z=-3))])

    def record(s):
        trace.append([s.meep_time(), s.get_field_point(mp.Ex, mp.Vector3(z=3)).real])

    sim.run(mp.at_every(.05, record), until=32)
    return trace


def coupling(power):
    if isinstance(power, list):
        if len(power) != 10 or any(type(p) not in (int,float) or not math.isfinite(p) or not 0 <= p <= 20 for p in power):
            raise ValueError("Expected ten bounded power samples")
        Path("power.txt").write_text("\n".join(map(str,power))+"\n")
        power = "schedule"
    import shutil
    shutil.copy(ROOT / "exchange.xml", "exchange.xml")
    exe = ROOT / "exchange"
    with subprocess.Popen([exe, "Heater", str(power)], stdout=subprocess.DEVNULL) as first:
        try:
            command(exe, "Body", str(power))
            if first.wait(timeout=10):
                raise ValueError("Heater failed")
        finally:
            if first.poll() is None:
                first.kill()
    return [list(map(float, row.split())) for row in Path("body.txt").read_text().splitlines()]


def run(name, value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Numeric input required")
    lo, hi, unit, axis = {
        "modelica": (.05, 2, "V", "s"), "fmi": (.05, 2, "V", "s"),
        "ngspice": (.05, 2, "V", "s"), "meep": (1, 2, "Ex (relative)", "ct / length"),
        "foam": (.1, 1, "max speed (m/s)", "s"),
        "precice": (1, 20, "rise (K)", "s")
    }[name]
    if not lo <= value <= hi:
        raise ValueError(f"Expected {lo} through {hi}")
    from cavity import cavity
    samples = dict(modelica=rc, fmi=lambda x: rc(x, True), ngspice=spice,
                   meep=pulse, foam=cavity, precice=coupling)[name](float(value))
    if len(samples) < 2 or any(len(row) != 2 or not all(map(math.isfinite, row)) for row in samples):
        raise ValueError("Invalid trace")
    return dict(engine=name, parameter=value, unit=unit, axis=axis, samples=samples,
                verification="unverified", origin="synthetic")


if __name__ == "__main__":
    data = json.load(sys.stdin)
    if set(data) != {"engine", "value"}:
        raise ValueError("Expected engine and value only")
    Path("result.json").write_text(json.dumps(run(data["engine"], data["value"]), allow_nan=False))
