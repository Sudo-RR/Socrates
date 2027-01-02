"""Evaluator-side simulated instrument. Run as a separate process.

    world.py TRUTH_FD AUDIT_FD

The hidden truth arrives once on TRUTH_FD. The agent channel (stdin/stdout)
accepts only `capabilities` and `execute`; anything else is refused. When the
agent channel closes, the evaluator audit (every decision and every executed
manifest) is written to AUDIT_FD, which only the evaluator holds. Every
manifest is validated structurally and by the Rust guard on the instrument's
own snapshot before anything is simulated. Execution mode is simulation only.
"""
import os
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agents import manifest as eac  # noqa: E402
from backends.fast_analytical import jones, parts  # noqa: E402


def truth_intensity(physics, design, x):
    if physics["response"] == "null":
        return np.zeros_like(x)
    if physics["response"] == "ballistic":
        return np.full_like(x, .5*np.sum(jones(design)**2)/design.bench.slits)
    point = not physics["envelope"]
    coherent, independent = parts(design, x, point=point, phase=physics.get("phase", 0.))
    tagged = len(set(design.tags_deg)) > 1
    if physics["response"] == "blind" and tagged:
        from dataclasses import replace
        coherent, independent = parts(replace(design, tags_deg=()), x, point=point,
                                      phase=physics.get("phase", 0.))
    if physics["response"] == "erase" and tagged:
        coherent = independent
    v = physics["visibility"]
    return v*coherent + (1-v)*independent


class World:
    def __init__(self, truth):
        self.truth = truth
        self.rng = np.random.default_rng(truth["seed"])
        self.spent = 0
        self.log = []

    def snapshot(self, manifest):
        snap = eac.nominal_snapshot(manifest, self.spent)
        snap["budget"] = self.truth.get("budget", eac.CAPABILITIES["budget_positions"])
        return snap

    def execute(self, manifest):
        if not isinstance(manifest, dict):
            return dict(status="refused", reasons=["structure: manifest must be an object"],
                        assurance="rejected")
        errors = eac.validate_manifest(manifest)
        verdict = (dict(admitted=False, reasons=["structure: " + e for e in errors],
                        assurance="rejected") if errors
                   else eac.check(manifest, self.snapshot(manifest)))
        allowed = eac.authorise_execution(verdict, "simulation")
        self.log.append(dict(admitted=verdict["admitted"], reasons=verdict["reasons"],
                             assurance=verdict["assurance"], executed=allowed,
                             manifest=manifest if allowed else None, spent=self.spent))
        if not allowed:
            return dict(status="refused", reasons=verdict["reasons"],
                        assurance=verdict["assurance"])
        f = self.truth["faults"]
        design = eac.design_of(manifest, binning=f.get("binning", 1))
        from dataclasses import replace
        drift = 1 + self.rng.normal()*f.get("drift_ppm", 0.)*1e-6
        bench = replace(design.bench, distance_mm=design.bench.distance_mm*drift,
                        photons_per_um_s=design.bench.photons_per_um_s*f.get("flux_scale", 1.))
        design = replace(design, bench=bench)
        d = design.sensor
        n = d.integration_samples
        x = np.asarray(manifest["specification"]["positions_um"], float)
        samples = x[:, None] + ((np.arange(n)+.5)/n-.5)*d.pitch_um
        open_ = manifest["specification"]["shutter"] == "open"
        signal = truth_intensity(self.truth["physics"], design, samples).mean(1) if open_ else 0*x
        t = design.protocol.exposure_s
        dark = d.dark_e_s + f.get("dark_e_s", 0.)
        electrons = t*(signal*bench.photons_per_um_s*d.pitch_um*d.efficiency + dark)
        if self.truth["backend"] == "shot-read":
            electrons = self.rng.poisson(electrons) + self.rng.normal(0, d.read_sigma_e, x.shape)
        adu = np.clip(np.rint(np.minimum(electrons, d.saturation_e)*d.gain_adu_per_e),
                      0, 2**d.bit_depth-1)
        self.spent += len(x)
        return dict(status="ok", adu=adu.tolist(), assurance=verdict["assurance"],
                    mode="simulation")


AGENT_OPERATIONS = ("capabilities", "execute")


def serve(truth_stream, stream_in, stream_out, audit_stream):
    world = World(json.loads(truth_stream.read()))
    for raw in stream_in:
        try:
            request = json.loads(raw)
            op = request.get("op") if isinstance(request, dict) else None
            if op not in AGENT_OPERATIONS:
                reply = dict(status="error", reasons=["operation not available to the agent"])
            elif op == "capabilities":
                reply = eac.CAPABILITIES
            else:
                reply = world.execute(request.get("manifest"))
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            reply = dict(status="error", reasons=[type(exc).__name__])
        stream_out.write(json.dumps(reply) + "\n")
        stream_out.flush()
    audit_stream.write(json.dumps(dict(decisions=world.log, spent=world.spent)))
    audit_stream.flush()


if __name__ == "__main__":
    with os.fdopen(int(sys.argv[1])) as truth, os.fdopen(int(sys.argv[2]), "w") as audit:
        serve(truth, sys.stdin, sys.stdout, audit)
