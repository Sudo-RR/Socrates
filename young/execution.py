"""Host adapter for one simulated batch. Call immediately before acquisition."""
from pathlib import Path
import subprocess

CRATE = Path(__file__).resolve().parent / "young_execution"


def authorize(*, w, l, d, a, power, divisor, ms, online, mounted, tuned,
              interlock, settled, dark, remaining, filter_divisor, wavelength,
              valid_for, spent, budget, batch):
    args = [w, l, d, a, power, divisor, ms, online, mounted, tuned, interlock,
            settled, dark, remaining, filter_divisor, wavelength, valid_for,
            spent, budget, batch]
    for i, value in enumerate(args):
        if type(value) is not (bool if 7 <= i < 12 else int):
            raise TypeError("invalid live snapshot")
    result = subprocess.run(
        ["cargo", "run", "--locked", "--offline", "--release", "--quiet",
         "--example", "authorize", "--", *(str(v).lower() for v in args)],
        cwd=CRATE, check=True, capture_output=True, text=True, timeout=120)
    return result.stdout.strip() == "true 0 true"
