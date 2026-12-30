# Physical Discovery Lab

A virtual implementation of the three layers in [Experiment-as-Code Labs, §3](https://arxiv.org/html/2605.04375v1). A scientist supplies a measurement objective. A planner proposes a setup. The lab checks it, schedules instrument operations and returns observations and a decision trace.

[Implementation plan and limits](eac/PLAN.md) · [Lab scheduler](eac/runtime.mjs) · [First experiment](young/bench/objective.json) · [Lean assumptions](young/theory/Optics.lean)

## Try the virtual lab

Open young-lab.html from the Bench workflow artifact or [build locally](young/bench/README.md). Click **Run campaign**. Watch the bench change wavelength, compare the detector estimate to the model and export the trace. Run again and disconnect the detector during collection to inspect the partial run.

The default planner is deterministic. The CLI accepts external proposals. No AI service runs automatically. All observations are synthetic. Formal verification of the implementation remains pending.

The [manual optics reference](young/README.md), [harmonic oscillator](oscillator.py) and [dataset workflow](main.py) remain separate examples.
