# Physical Discovery Lab

A virtual implementation of the three layers in [Experiment-as-Code Labs, §3](https://arxiv.org/html/2605.04375v1). A scientist supplies a measurement objective. A planner proposes a setup. The lab checks it, schedules instrument operations and returns observations and a decision trace.

[Implementation plan and limits](eac/PLAN.md) · [Lab scheduler](eac/runtime.mjs) · [First experiment](young/bench/objective.json) · [Lean assumptions](young/theory/Optics.lean)

[Project briefings](docs/briefings/README.md) · [Four-minute demonstration](docs/briefings/demo.md) · [Verification case study proposal](docs/briefings/harmonic.md)

[Run the three design challenges](young/DEMO.md) · [Review verification inputs](young/REVIEW.md)

## Try the virtual lab

Open young-lab.html from the Bench workflow artifact or [build locally](young/bench/README.md). Click **Run campaign**. Watch the bench change wavelength, compare the detector estimate to the model and export the trace. Run again and disconnect the detector during collection to inspect the partial run.

The default planner is deterministic. The CLI accepts external proposals. No AI service runs automatically. All observations are synthetic. Formal verification of the implementation remains pending.

The [manual optics reference](young/README.md), [harmonic oscillator](oscillator.py) and [dataset workflow](main.py) remain separate examples.

## Demonstration sequence

1. Run **Single station**. The default sweep stops each exposure when the detector peak reaches its target. Open **Review paired observations** and test the synthetic controls to see two warnings at 650 nm.
2. Choose **Automatic failover**, start a campaign and disconnect the detector after the first batch. The lab retains spent detections and recalibrates a fixed station if sufficient budget remains.
3. Choose **Replay planner challenge**. The initial proposal is incompatible with the changed inventory. The revision runs to completion but misses all three peak targets. Export its trace to inspect the attempts.

The [implementation notes](eac/PLAN.md) include the live JSON Lines interface for an external planner, a restart exercise and the offline evidence format. The browser replays recorded proposals locally.

## Local engineering workbench

[Launch the signal editor and 3D finite-element workbench](platform/workbench/README.md). Compose Rust simulation graphs, construct solid features, generate a mesh, run preset thermal or elastic studies and inspect VTK fields. Requires local tools. All results are synthetic and unverified.
