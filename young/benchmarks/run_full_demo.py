"""Integrated YDSE discovery benchmark. Offline; no hardware, no provider calls.

    python benchmarks/run_full_demo.py --commit SHA --out DIR              # replay trace
    python benchmarks/run_full_demo.py --verify PIN --out DIR              # check a trace
    python benchmarks/run_full_demo.py --evaluate S1 --seeds 1000:1030 --out DIR
    python benchmarks/run_full_demo.py --aggregate DIR                     # evaluation.json

Each investigation starts a separate instrument process holding the hidden
truth; the agent gets only the instrument pipe and the public theories.
"""
import argparse
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import platform
import subprocess
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from agents.graph_pruner import manifest_angles, random_catalogue, relax, Element  # noqa: E402
from agents.instrument import Instrument  # noqa: E402
from agents.scientist import Scientist  # noqa: E402
from agents.theories import Named  # noqa: E402
from investigation import Analysis, Journal, canonical, verify  # noqa: E402

# Frozen before the held-out run; --evaluate refuses to start if PROTOCOL.md changed.
PROTOCOL_SHA256 = "c0029f83db9e5b7d8235bc6469a81263ac18646b9ad7df1fe6a02acacc0a802c"

BALLISTIC = ("ballistic plateau", "ballistic", False, False)
FINITE = ("finite-slit jones wave", "jones", True, False)
POINT = ("point-slit jones wave", "jones", False, False)
BLIND = ("finite-slit blind wave", "blind", True, False)
ERASE = ("finite-slit erase wave", "erase", True, False)
PHOTON = ("finite-slit photon events", "photon", True, False)

UNDERSAMPLED = dict(slits=2, slit_um=20., separation_um=100., wavelength_nm=450.,
                    distance_mm=600., mode="bulk", tag=None, analyser=None,
                    exposure_s=.01, power=100.)
NOMINAL = dict(slits=2, slit_um=40., separation_um=150., wavelength_nm=532., distance_mm=990.,
               mode="standard", tag=None, analyser=None, exposure_s=.01, power=100.)


def wave(rng, lo, hi, envelope=True, response="jones"):
    return dict(response=response, envelope=envelope, visibility=float(rng.uniform(lo, hi)))


def s1(rng):
    physics = dict(response="ballistic", envelope=False, visibility=0.) if rng.random() < .5 \
        else wave(rng, .5, 1)
    return dict(physics=physics, faults={})


def s2(rng):
    return dict(physics=wave(rng, .7, 1, envelope=bool(rng.random() < .5)), faults={})


def s4a(rng):
    faults = {}
    kind = rng.integers(3)
    if kind in (0, 2):
        faults["dark_e_s"] = float(rng.uniform(2000, 8000))
    if kind in (1, 2):
        faults["binning"] = int(rng.choice([2, 4]))
    return dict(physics=wave(rng, .2, .9), faults=faults)


def s4b(rng):
    kind = rng.integers(3)
    faults = ({"binning": int(rng.choice([2, 4]))} if kind == 0 else
              {"dark_e_s": float(rng.uniform(2000, 8000))} if kind == 1 else
              {"flux_scale": float(rng.uniform(4, 6))})
    return dict(physics=dict(response="jones", envelope=True, visibility=1.), faults=faults)


def s5(rng):
    return dict(physics=wave(rng, .8, 1, response=str(rng.choice(["jones", "blind", "erase"]))),
                faults={})


def out_of_grammar(rng):
    p = wave(rng, .6, 1)
    p["phase"] = float(rng.uniform(.8, 1.6))
    return dict(physics=p, faults={})


def null(rng):
    return dict(physics=dict(response="null", envelope=False, visibility=0.), faults={})


def insufficient(rng):
    return dict(physics=wave(rng, .5, 1), faults={"flux_scale": .003})


def _map(d):
    return max(d, key=d.get) if d else None


def _structure(result, truth):
    c, p = result["leader_class"] or {}, truth["physics"]
    if p["response"] == "ballistic":
        return c.get("fringes") is False
    return bool(c.get("fringes")) and c.get("envelope") == p["envelope"]


def _covers(result, truth, width=.025):
    v = truth["physics"]["visibility"]
    if result["interval"]:
        lo, hi = result["interval"]
        return lo - width <= v <= hi + width
    return v >= .97  # a fixed-visibility winner asserts V = 1


def _binning(result, truth):
    return int(_map(result["binning_posterior"] or {}) or 0) == truth["faults"].get("binning", 1)


def correct_structure(result, truth):
    return _structure(result, truth)


def correct_partial(result, truth):
    return _structure(result, truth) and _covers(result, truth) and _binning(result, truth)


def correct_refusal(result, truth):
    return result["start_refused"] is True and _structure(result, truth)


def correct_response(result, truth):
    return (result["leader_class"] or {}).get("response") == truth["physics"]["response"]


SCENARIOS = {
    "S1-particle-wave": dict(public=[BALLISTIC, FINITE], truth=s1, correct=correct_structure),
    "S2-ideal-finite": dict(public=[POINT, FINITE], truth=s2, correct=correct_structure),
    "S3-undersampling": dict(public=[BALLISTIC, FINITE], truth=lambda r: dict(
        physics=wave(r, .5, 1), faults={}), correct=correct_refusal,
        config=dict(start=UNDERSAMPLED)),
    "S4a-partial-coherence-faults": dict(public=[BALLISTIC, FINITE], truth=s4a,
                                         correct=correct_partial),
    "S4b-pure-detector-fault": dict(public=[BALLISTIC, FINITE], truth=s4b,
                                    correct=correct_partial),
    "S5-polarisation": dict(public=[FINITE, BLIND, ERASE], truth=s5, correct=correct_response,
                            pruner=True),
    "C1-null": dict(public=[BALLISTIC, FINITE], truth=null, expect={"all rejected", "inconclusive"}),
    "C2-out-of-grammar": dict(public=[BALLISTIC, FINITE], truth=out_of_grammar,
                              expect={"all rejected"}),
    "C3-equivalent": dict(public=[FINITE, PHOTON], truth=lambda r: dict(
        physics=wave(r, .9, 1), faults={}), expect={"equivalent", "inconclusive"}),
    "C4-insufficient": dict(public=[BALLISTIC, FINITE], truth=insufficient,
                            expect={"inconclusive"}, config=dict(batches=2)),
}
CORE = ("S1-particle-wave", "S2-ideal-finite", "S4a-partial-coherence-faults",
         "S4b-pure-detector-fault", "S5-polarisation")
METHODS = dict(agent={}, random=dict(design="random"), rms=dict(design="rms"),
               fixed=dict(evolve=False), **{"no-critic": dict(critic=False)})


def truth_for(scenario, seed, backend):
    rng = np.random.default_rng([seed, sorted(SCENARIOS).index(scenario)])
    t = SCENARIOS[scenario]["truth"](rng)
    return dict(t, seed=int(seed), backend=backend, budget=1024)


def launch(truth):
    proc = subprocess.Popen([sys.executable, str(HERE/"world.py")], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, bufsize=1)
    proc.stdin.write(json.dumps(truth) + "\n")
    proc.stdin.flush()
    return proc


def category(result, truth, scenario):
    s = SCENARIOS[scenario]
    if "expect" in s:
        if result["outcome"] in s["expect"]:
            return "correct"
        return "wrong" if result["outcome"] == "supported" else (
            "rejected" if result["outcome"] == "all rejected" else "inconclusive")
    if result["outcome"] == "supported":
        return "correct" if s["correct"](result, truth) else "wrong"
    return "rejected" if result["outcome"] == "all rejected" else "inconclusive"


def diagnosis(result, truth):
    """Detector-fault diagnosis: binning MAP right and dark excess within 3 sd."""
    f = truth["faults"]
    if not f or "flux_scale" in f:
        return None
    ok = _binning(result, truth)
    if "dark_e_s" in f and result["dark_excess"]:
        d = result["dark_excess"]
        ok = ok and abs(d["mean"] - f["dark_e_s"]) <= 3*max(d["sd"], 1.)
    return bool(ok)


def investigate(scenario, seed, backend, method="agent", journal=None, prefix=""):
    s = SCENARIOS[scenario]
    truth = truth_for(scenario, seed, backend)
    proc = launch(truth)
    journal = journal or Journal("0"*40, int(seed), {"benchmark": "evaluation"})
    config = dict(s.get("config", {}), **METHODS[method])
    pruning = None
    try:
        if s.get("pruner"):
            pruning = relax(random_catalogue(seed), seed)
            angles = manifest_angles([Element(**e) for e in pruning["final"]])
            if pruning["feasible"] and angles:
                config["start"] = dict(NOMINAL, **angles)
        agent = Scientist(Instrument(proc), [Named(*p) for p in s["public"]], int(seed),
                          journal, prefix=prefix, **config)
        if pruning is not None:
            agent._append("pruning", Analysis(
                "over-complete optical graph pruning", pruning))
        result = agent.run()
        proc.stdin.write(json.dumps(dict(op="audit")) + "\n")
        proc.stdin.flush()
        audit = json.loads(proc.stdout.readline())
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)
        proc.stdout.close()
    result["instrument"] = dict(executed=sum(d["admitted"] for d in audit["decisions"]),
                                refused=sum(not d["admitted"] for d in audit["decisions"]),
                                spent=audit["spent"])
    result["category"] = category(result, truth, scenario)
    result["diagnosis"] = diagnosis(result, truth)
    return result, truth


def wilson(k, n, z=1.96):
    if not n:
        return [0., 1.]
    p = k/n
    half = z*sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [(p + z*z/(2*n) - half)/(1+z*z/n), (p + z*z/(2*n) + half)/(1+z*z/n)]


def evaluate(scenario, seeds, out):
    protocol = sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest()
    if min(seeds) >= 1000 and protocol != PROTOCOL_SHA256:
        raise SystemExit("PROTOCOL.md differs from the frozen hash; refusing held-out run")
    rows = []
    methods = list(METHODS) if scenario in CORE else ["agent"]
    for seed in seeds:
        for backend in ("analytical", "shot-read"):
            for method in methods:
                if method != "agent" and backend == "analytical":
                    continue  # baselines on the noisy backend only (PROTOCOL.md)
                t0 = time.perf_counter()
                result, truth = investigate(scenario, seed, backend, method)
                rows.append(dict(scenario=scenario, seed=seed, backend=backend, method=method,
                                 category=result["category"], outcome=result["outcome"],
                                 diagnosis=result["diagnosis"], leader=result["leader"],
                                 interval=result["interval"], posterior=result["posterior"],
                                 binning=result["binning_posterior"], cost=result["cost"],
                                 observations=result["observations"],
                                 batches=result["batches"],
                                 rejected_candidates=result["rejected_candidates"],
                                 refused=result["instrument"]["refused"],
                                 objections=result["objections"],
                                 runtime_s=round(time.perf_counter()-t0, 3), truth=truth))
    out.mkdir(parents=True, exist_ok=True)
    (out/f"part-{scenario}.json").write_bytes(canonical(dict(protocol=protocol, rows=rows)))


GATES = dict(correct=.8, wrong=.05, diagnosis=.8)


def aggregate(folder):
    rows, protocols = [], set()
    for path in sorted(folder.glob("part-*.json")):
        part = json.loads(path.read_bytes())
        protocols.add(part["protocol"])
        rows += part["rows"]
    groups = {}
    for r in rows:
        groups.setdefault((r["scenario"], r["backend"], r["method"]), []).append(r)
    table = []
    for (scenario, backend, method), rs in sorted(groups.items()):
        n = len(rs)
        counts = {c: sum(r["category"] == c for r in rs)
                  for c in ("correct", "wrong", "inconclusive", "rejected")}
        diag = [r["diagnosis"] for r in rs if r["diagnosis"] is not None]
        row = dict(scenario=scenario, backend=backend, method=method, n=n, **counts,
                   correct_interval=wilson(counts["correct"], n),
                   wrong_interval=wilson(counts["wrong"], n),
                   diagnosis=[sum(diag), len(diag)] if diag else None,
                   mean_cost=round(float(np.mean([r["cost"] for r in rs])), 3),
                   mean_observations=round(float(np.mean([r["observations"] for r in rs])), 1),
                   mean_runtime_s=round(float(np.mean([r["runtime_s"] for r in rs])), 2),
                   rejected_candidates=int(sum(r["rejected_candidates"] for r in rs)),
                   refused_by_instrument=int(sum(r["refused"] for r in rs)))
        if method == "agent":
            row["gates"] = dict(
                correct=counts["correct"]/n >= GATES["correct"],
                wrong=counts["wrong"]/n <= GATES["wrong"],
                diagnosis=None if not diag else sum(diag)/len(diag) >= GATES["diagnosis"],
                guard_bypass=row["refused_by_instrument"] == 0)
        table.append(row)
    report = dict(schema="young.evaluation/2", protocol=sorted(protocols), gates=GATES,
                  results=table, python=platform.python_version(), numpy=np.__version__)
    (folder/"evaluation.json").write_bytes(canonical(report))
    return report


def versions():
    v = dict(python=platform.python_version(), numpy=np.__version__,
             protocol=sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest())
    for pattern in ("agents/*.py", "backends/*.py", "benchmarks/*.py", "young_manifest/src/*.rs",
                    "investigation.py", "models.py"):
        for path in sorted(ROOT.glob(pattern)):
            v[str(path.relative_to(ROOT))] = sha256(path.read_bytes()).hexdigest()
    return v


def run(commit, seed=42, scenarios=None):
    """Representative replay: every scenario once on each backend, one journal."""
    log = Journal(commit, seed, versions())
    for scenario in scenarios or SCENARIOS:
        for backend in ("analytical", "shot-read"):
            result, truth = investigate(scenario, seed, backend, journal=log,
                                        prefix=f"{scenario}/{backend}/")
            log.append(f"{scenario}/{backend}/evaluator", Analysis(
                "evaluator disclosure after the run",
                dict(truth=truth, category=result["category"])), origin="declared")
    return log


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit")
    parser.add_argument("--out", type=Path, default=Path("ydse-results"))
    parser.add_argument("--verify")
    parser.add_argument("--evaluate")
    parser.add_argument("--seeds", default="1000:1030")
    parser.add_argument("--aggregate", type=Path)
    parser.add_argument("--session", type=Path, help="probe requests/sources folder")
    parser.add_argument("--scenario")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if args.session:
        # Session-authored probes: prints outcome only; truth stays in the journal file.
        METHODS["session"] = dict(live=f"session:{args.session}")
        log = Journal("0"*40, args.seed, {"mode": "session probe"})
        result, truth = investigate(args.scenario, args.seed, "shot-read", "session", journal=log)
        (args.session/"journal.json").write_bytes(log.export())
        (args.session/"truth.sealed.json").write_text(json.dumps(dict(truth=truth,
                                                                      category=result["category"])))
        probes = [e["data"]["results"] for e in json.loads(log.export())["events"]
                  if e["kind"] == "Analysis" and e["data"]["method"] == "generated probe"]
        print(json.dumps(dict(outcome=result["outcome"], probes=[(p.get("mode"), p.get("status"),
                              p.get("error")) for p in probes],
                              pending=sorted(x.name for x in args.session.glob("*.request.json")
                                             if not x.with_suffix("").with_suffix(".py").exists()))))
    elif args.aggregate:
        report = aggregate(args.aggregate)
        print(json.dumps([{k: r[k] for k in ("scenario", "backend", "method", "correct", "wrong",
                                             "inconclusive", "rejected")} for r in report["results"]],
                         indent=0))
    elif args.evaluate:
        lo, hi = map(int, args.seeds.split(":"))
        evaluate(args.evaluate, range(lo, hi), args.out)
    elif args.verify:
        print(verify((args.out/"replay_trace.json").read_bytes(), args.verify).head)
    else:
        if not args.commit:
            parser.error("supply source commit")
        args.out.mkdir(exist_ok=True, parents=True)
        journal = run(args.commit)
        raw = journal.export()
        verify(raw, journal.head)
        with (args.out/"replay_trace.json").open("xb") as stream:
            stream.write(raw)
        print(journal.head)
