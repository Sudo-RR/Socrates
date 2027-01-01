"""Build a self-contained offline report from fresh Rust runs."""
import json
from benchmark import evaluate
from discovery import discover
from handover import freeze
from campaign_runner import run
from landscape import campaign, ROOT


def render(data, benchmark, sweeps, packet=None):
    payload = json.dumps(dict(data=data, benchmark=benchmark, sweeps=sweeps, discovery=discover(),
                              reviewJSON=json.dumps(packet or freeze(), allow_nan=False)),
                         allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return (ROOT / "explorer.html").read_text().replace("EXPLORER_PAYLOAD", payload)


def demo(packet=None):
    base = json.loads((ROOT / "cases/ready.json").read_text())
    jobs = [dict(base, wave_nm=[w, w+2], events=1000) for w in (600, 531, 531)]
    sweeps = [run(jobs, budget, fault=fault) for budget, fault in
              [(3000, "none"), (3000, "busy:1"), (3000, "interlock:2"), (2999, "none")]]
    return render(campaign(42, 12, rust=True), evaluate(), sweeps, packet)


if __name__ == "__main__":
    print(demo())
