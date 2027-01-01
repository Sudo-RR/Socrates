"""Single-station, synthetic Young sweep. No physical driver."""
import argparse
import json
import subprocess
from pathlib import Path

from lab import FIELDS, check, sample

ROOT = Path(__file__).resolve().parent


def run(designs, budget, seed=42, fault="none", *, incoherent=False):
    if not 1 <= len(designs) <= 8 or type(budget) is not int or not 1 <= budget <= 100000:
        raise ValueError("invalid sweep size or budget")
    if fault != "none" and fault not in {f"{k}:{i}" for k in ("busy", "interlock")
                                         for i in range(len(designs))}:
        raise ValueError("unknown fault")
    lines = []
    for d in designs:
        check(d)  # validate representation before serialization
        fields = [x for key in FIELDS for x in d[key]] + [d["slit_um"], d["events"]]
        lines.append(" ".join(map(str, fields)))
    result = subprocess.run(
        ["cargo", "run", "--quiet", "--release", "--offline", "--locked",
         "--", str(budget), fault], cwd=ROOT / "sweep", text=True,
        input="\n".join(lines), capture_output=True, timeout=120, check=True)
    trace = result.stdout.splitlines()
    rows = []
    status = "incomplete"
    gate = None
    spent = 0
    for line in trace:
        kind, raw, *values = line.split()
        i = int(raw)
        if kind == "gate":
            gate = (i, values)
        elif kind == "step":
            phase, after, total = map(int, values)
            if phase == 3:
                if gate != (i, ["0", "1"]) or total != spent + designs[i]["events"] or total > budget:
                    raise RuntimeError("invalid authorization trace")
                gate = None
                spent = total
                rows.append(dict(id=i, counts=sample(designs[i], seed+i, incoherent=incoherent)))
            if after == 4:
                status = "completed"
        elif kind in ("reject", "stop"):
            status = kind
        else:
            raise RuntimeError("unknown trace entry")
    if status == "incomplete" or (status == "completed" and len(rows) != len(designs)):
        raise RuntimeError("incomplete sweep")
    return dict(origin="synthetic", incoherent=incoherent, status=status, seed=seed, designs=designs, fault=fault,
                budget=budget, spent=spent, trace=trace, observations=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=3000)
    parser.add_argument("--fault", default="none")
    args = parser.parse_args()
    base = json.loads((ROOT / "cases/ready.json").read_text())
    jobs = [dict(base, wave_nm=[w, w+2], events=1000) for w in (600, 531, 531)]
    print(json.dumps(run(jobs, args.budget, fault=args.fault)))
