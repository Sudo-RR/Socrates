"""Offline synthetic YDSE investigation. No hardware or provider calls."""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from math import sqrt
import platform
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from agents.code_explorer import replay
from agents.graph_pruner import catalogue, prune
from agents.oed_selector import evidence, select
from agents.search import search, design, evaluate
from agents.socratic_critic import audit
from agents.theory_generator import Expression, evolve
from backends.fast_analytical import Analytical, adc, electrons
from backends.realistic_bench import Fault, Realistic
from investigation import canonical, digest, Journal, Analysis, verify, unique


LABELS = ("ballistic plateau", "point wave", "finite wave")


def settings(seed):
    rng = np.random.default_rng(seed)
    spec = search(seed, 1)["best"]["specification"].copy()
    spec.update(wavelength_nm=float(rng.uniform(490, 640)), separation_um=float(rng.uniform(175, 240)),
                slit_um=float(rng.uniform(32, 53)))
    return spec


def sigma(mu):
    return np.sqrt(np.maximum(mu, 0)+4+(.01*mu)**2)


def compare(b, backend, seed, stage, method="information"):
    # Predeclare the scan including the first diffraction zero on both sides.
    a = b.bench
    period, zero = a.scale_um2/a.separation_um, a.scale_um2/a.slit_um
    radius = period/2 if stage == 1 else zero
    x = np.linspace(-radius, radius, 65)
    first = audit(b, [-period/2, period/2], envelope=stage == 2)
    final = audit(b, x, envelope=stage == 2, concluding=True)
    if not final["may_conclude"]:
        raise ValueError("unresolved critique")
    nominal = Analytical()
    finite = nominal.predict(b, x)
    if stage == 1:
        rival = nominal.predict(b, x, density=lambda t: np.full_like(t, .5))
    else:
        rival = nominal.predict(b, x, point=True)
    means = np.array([rival, finite])
    offsets = (-1., 0., 1.)
    score = select([1, 1], means, sigma(means), offsets)
    order = np.argsort(-np.asarray(score["bits"]), kind="stable")
    if method == "random":
        order = np.random.default_rng(seed+21).permutation(len(x))
    elif method == "rms":
        order = np.argsort(-abs(rival-finite), kind="stable")
    ids = sorted(order[:8].tolist())
    plan = dict(labels=[LABELS[stage-1], LABELS[2]], positions_um=x.tolist(),
                means_adu=means.tolist(), selection=score, selected=ids,
                method=method, offsets_adu=offsets, alpha=.01, threshold=.95)
    pin = digest(plan)
    y = backend.observe(b, x[ids], 1., seed+stage)
    fit = evidence([1, 1], means[:, ids], y, sigma(means[:, ids]), offsets)
    return dict(plan=plan, pin=pin, initial=first, final=final, observed_adu=y.tolist(), fit=fit)


def diagnose(b, y, x, dark, pitch):
    corrected = replace(b, sensor=replace(b.sensor, dark_e_s=dark, pitch_um=pitch))
    gate = audit(corrected, x, calibration=True, fault=True, concluding=True)
    if not gate["may_conclude"]:
        return dict(outcome="inconclusive", gate=gate)
    grid = np.arange(21)/20
    mu = np.array([Analytical().predict(corrected, x, v) for v in grid])
    fit = evidence(np.ones(len(grid)), mu, y, sigma(mu))
    estimate = float(grid[np.argmax(fit["posterior"])])
    return dict(gate=gate, fit=fit, estimate=estimate, outcome=fit["outcome"],
                detector_updated=pitch != b.sensor.pitch_um or dark != b.sensor.dark_e_s,
                calibration=dict(dark_e_s=dark, pitch_um=pitch))


def fault_case(b, seed, noisy, pure):
    f = Fault(binning=4) if pure else Fault(dark_e_s=6000.)
    truth = 1. if pure else .45
    x = np.linspace(-16000, 16000, 65)
    objection = audit(b, x, fault=True)
    instrument = Realistic(f, noise=noisy)
    # Independent synthetic width standard and 64 one-second shutter readings.
    rng = np.random.default_rng(seed+99)
    dark = b.sensor.dark_e_s+f.dark_e_s
    if noisy:
        dark = float((rng.poisson(dark, 64)+rng.normal(0, b.sensor.read_sigma_e, 64)).mean())
    measured_pitch = b.sensor.pitch_um*f.binning
    y = instrument.observe(b, x, truth, seed+3)
    result = diagnose(b, y, x, dark, measured_pitch)
    return dict(objection=objection, positions_um=x.tolist(), observed_adu=y.tolist(),
                diagnosis=result)


def evolve_scan(b, scan, seed, method):
    x, y = scan["positions_um"], scan["observed_adu"]
    d = scan["diagnosis"]["calibration"]
    calibrated = replace(b, sensor=replace(b.sensor, **d))

    def predict(m):
        return adc(calibrated.sensor, electrons(calibrated, x,
                   density=lambda t: m.evaluate(calibrated.bench, t)))

    initial = [Expression(False, 0, 0.), Expression(False, 1, 1.)]
    return evolve(initial, predict, y, sigma(np.array(y)), seed, baseline=method)


def investigate(seed, noisy):
    spec = settings(seed)
    # Restrict phase discrimination to untagged two-path designs and a wide
    # enough scan. Rank geometries by discrimination per unit exposure cost.
    def objective(candidate):
        if candidate.bench.slits != 2 or candidate.tags_deg or candidate.analyser_deg is not None:
            return 0.
        a = candidate.bench
        x = [a.scale_um2/(2*a.separation_um), a.scale_um2/a.slit_um]
        mu = np.array([Analytical().predict(candidate, x, v) for v in (0, 1)])
        return max(select([1, 1], mu, sigma(mu))["bits"])

    landscape = search(seed, 48, score=objective)
    b = design(landscape["best"]["specification"])
    backend = Realistic() if noisy else Analytical()
    aggressive = dict(spec, separation_um=650., mode="coarse", distance_mm=450.)
    rejected = evaluate(aggressive)
    revised = evaluate(dict(aggressive, mode="fine", distance_mm=3900., separation_um=280.))
    if rejected.get("reason") != "undersampled" or revised["status"] != "eligible":
        raise ValueError("admission regression")
    calibration_design = design(spec)
    scan = fault_case(calibration_design, seed, noisy, False)
    probe = replay(scan["observed_adu"])
    if probe["status"] != "ok":
        raise RuntimeError("probe failed")
    return dict(backend=backend.name, configuration=asdict(b), seed=seed, landscape=landscape,
                calibration_configuration=asdict(calibration_design),
                comparisons=[compare(b, backend, seed, stage) for stage in (1, 2)],
                guard=[rejected, revised], partial=scan, detector=fault_case(calibration_design, seed, noisy, True),
                probe=probe, evolution=evolve_scan(calibration_design, scan, seed, "evolve"))


def interval(k, n):
    z = 1.96
    p = k/n
    half = z*sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [(p+z*z/(2*n)+sign*half)/(1+z*z/n) for sign in (-1, 1)]


def evaluation():
    counts = {}

    def tally(name, outcome, correct):
        row = counts.setdefault(name, dict(correct=0, wrong=0, inconclusive=0, rejected=0))
        category = (("correct" if correct else "wrong") if outcome == "supported" else
                    "rejected" if outcome == "all rejected" else "inconclusive")
        row[category] += 1

    for seed in range(1000, 1030):
        b = design(settings(seed))
        for backend in (Analytical(), Realistic()):
            name = backend.name
            for stage in (1, 2):
                for method in ("information", "random", "rms"):
                    fit = compare(b, backend, seed, stage, method)["fit"]
                    tally(f"{name}/{stage}/{method}", fit["outcome"], fit["winner"] == 1)
            for pure in (False, True):
                case = fault_case(b, seed, name == "shot-read", pure)
                r = case["diagnosis"]
                tally(name+("/binning" if pure else "/partial"), r["outcome"],
                      r["detector_updated"] and r["estimate"] == (1. if pure else .45))
                if not pure:
                    for method in ("fixed", "random", "evolve"):
                        last = evolve_scan(b, case, seed, method)[-1]
                        fit = last["evidence"]
                        target = Expression(True, 1, .45).formula
                        tally(name+"/"+method, fit["outcome"],
                              fit["winner"] is not None and last["formulas"][fit["winner"]] == target)
    for row in counts.values():
        row["interval"] = interval(row["correct"], 30)
        row["pass"] = row["correct"] >= 24 and row["wrong"] <= 1
    return counts


def run(commit):
    versions = dict(python=platform.python_version(), numpy=np.__version__,
                    protocol=sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest())
    for folder in ("backends", "agents", "benchmarks"):
        for path in sorted((ROOT/folder).glob("*.py")):
            versions[str(path.relative_to(ROOT))] = sha256(path.read_bytes()).hexdigest()
    log = Journal(commit, 42, versions)
    for method in ("grid", "random", "hybrid"):
        log.append(method, Analysis("virtual search", search(42, 48, method)))
    for noisy in (False, True):
        result = investigate(42, noisy)
        log.append(result["backend"], Analysis("simulation", result), ["hybrid"])
    log.append("polarisation", Analysis("subset optimisation", prune(catalogue())))
    checks = dict(equivalent=evidence([1, 1], [[1], [1]], [1], 1),
                  null=evidence([1, 1], [[0], [50]], [0], 1),
                  insufficient=evidence([1, 1], [[1], [2]], [1], 100),
                  rejected=evidence([1, 1], [[1], [2]], [99], 1))
    log.append("controls", Analysis("negative controls", checks))
    return log


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit")
    parser.add_argument("--out", type=Path, default=Path("ydse-results"))
    parser.add_argument("--verify")
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    path = args.out/"replay_trace.json"
    if args.verify:
        print(verify(path.read_bytes(), args.verify).head)
    else:
        if not args.commit:
            parser.error("supply source commit")
        args.out.mkdir(exist_ok=True, parents=True)
        journal = run(args.commit)
        raw = journal.export()
        verify(raw, journal.head)
        with path.open("xb") as stream:
            stream.write(raw)
        print(journal.head)
        if args.evaluate:
            with (args.out/"evaluation.json").open("xb") as stream:
                stream.write(canonical(evaluation()))
