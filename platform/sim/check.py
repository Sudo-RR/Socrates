"""Compare Rust CLI output with an independent adaptive ODE integration."""
import json
import subprocess
from pathlib import Path

from scipy.integrate import solve_ivp


def simulate(name):
    data = Path(f"examples/{name}.json").read_bytes()
    result = subprocess.check_output(["target/debug/lab-sim"], input=data)
    trace = json.loads(result)
    assert trace["project"] == json.loads(data)
    assert trace["verification"] == "unverified"
    return trace["samples"]


def integrate(rhs, end, initial):
    return solve_ivp(rhs, (0, end), [initial], rtol=1e-11, atol=1e-13).y[0, -1]


rc = simulate("rc")
assert abs(integrate(lambda t, u: 5 - u, 1, 0) - rc["filter"][-1]) < 1e-9
loop = simulate("feedback")
rise = 0
for i, observed in enumerate(loop["body"]):
    assert abs(observed - rise) < 1e-9
    heat = 10 if rise < 4 else 0
    assert loop["heater"][i] == heat
    rise = integrate(lambda t, u: (heat - u) / 10, 0.1, rise)
print("Independent RC and sampled thermal feedback comparisons passed")

# Ideal equal-arm Michelson, one moving mirror and a linear photoreceiver.
from math import cos, tau

optical = simulate("optical")
rise = 0
for i, observed in enumerate(optical["body"]):
    assert abs(observed - rise) < 1e-9
    fraction = cos(tau * 2.3e-6 * rise / 532e-9)**2
    assert abs(optical["sensor"][i] - fraction) < 1e-9
    heat = (2 * fraction)**2 / 10
    rise = integrate(lambda t, u: (heat - u) / 10, 0.1, rise)
assert 0 < optical["controller"][-1] < 2
