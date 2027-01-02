"""Evaluator-side simulated instrument. Run as a separate process.

The first stdin line is the hidden truth (physics, faults, seed, backend).
Each later line is a request; each reply is one JSON line. The agent only
holds the pipe, never the truth. Every manifest is re-checked here with the
Rust guard on the instrument's own live snapshot before anything is simulated.
"""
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
        verdict = eac.check(manifest, self.snapshot(manifest))
        self.log.append(dict(admitted=verdict["admitted"], reasons=verdict["reasons"]))
        if not verdict["admitted"]:
            return dict(status="refused", reasons=verdict["reasons"])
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
        return dict(status="ok", adu=adu.tolist())


def serve(stream_in, stream_out):
    world = World(json.loads(stream_in.readline()))
    for raw in stream_in:
        request = json.loads(raw)
        try:
            if request["op"] == "capabilities":
                reply = eac.CAPABILITIES
            elif request["op"] == "execute":
                reply = world.execute(request["manifest"])
            elif request["op"] == "audit":
                # Evaluator only: every decision the instrument took.
                reply = dict(decisions=world.log, spent=world.spent)
            else:
                reply = dict(status="error", reasons=["unknown request"])
        except (KeyError, TypeError, ValueError) as exc:
            reply = dict(status="error", reasons=[type(exc).__name__])
        stream_out.write(json.dumps(reply) + "\n")
        stream_out.flush()


if __name__ == "__main__":
    serve(sys.stdin, sys.stdout)
