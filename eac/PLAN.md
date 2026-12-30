# Experiment-as-Code implementation plan

[Experiment-as-Code Labs, v1, §3](https://arxiv.org/html/2605.04375v1) sets the architecture. These interfaces and numerical policies are local implementation choices. Young’s double slit is the first adapter. This repository does not reproduce the paper’s physical laboratory.

## Milestone 1 · Local vertical slice

| Paper layer | Implemented | Acceptance check |
| --- | --- | --- |
| §3.1 Specification | Versioned [objective](../young/bench/objective.json) with wavelengths, acquisition policy and seed. [Compiler](../young/bench/campaign.mjs) binds the requested measurement to capabilities and emits a dependency graph. | A planner can supply a setup without changing the objective. Reject unknown fields, unsupported ranges and incompatible bindings before acquisition. |
| §3.2 Execution | [Rust virtual instruments](../young/bench/engine.rs) mount, accept a simulated dark reading, tune, expose and disarm. The host tracks online state and checks calibration lifetime in detections. | A bad dark reading blocks the run. A disconnect or expired calibration stops subsequent batches and preserves prior counts. |
| §3.3 Orchestration | [Generic scheduler](runtime.mjs) validates dependencies, leases the union of devices per job, serializes conflicting steps and advances independent jobs. A sweep reuses one mount and calibration. | Competing jobs queue, independent jobs can progress, cancellation releases devices and exceeding a declared budget fails closed. |

One tick advances each eligible step once. Drivers are trusted local code. Only data crosses the external proposal boundary. One process owns the simulated devices. The browser starts a fresh virtual lab per campaign.

## Planner interface

After building in young/bench, run these commands there with Node 22 or newer.

```sh
node cli.mjs inventory
node cli.mjs plan < objective.json > plan.json
node -p 'JSON.stringify(require("./plan.json").setup)' > setup.json
node cli.mjs run setup.json < objective.json > trace.json
node cli.mjs run < objective.json > local.json
node --test campaign.test.mjs
```

A planner may read the inventory and the previous trace, then supply a new setup or objective. The CLI accepts only the four setup fields listed by inventory, in any order. It reconstructs the graph locally. Invalid inputs return a nonzero exit code. Keep the source revision with the trace for replay. The source field records the input route, not the identity of its author.

Local search tries the inventory in listed order. It requires the tolerance checks at every wavelength plus at least eight pixels per fringe and eight periods, with worst-case minimum period count below 55 for the estimator. Each wavelength gets an equal maximum number of whole batches. Unused detections stay unspent. A peak threshold ends acquisition early. This heuristic makes no statistical precision guarantee.

The detector samples the coherent model. The analysis scans histogram Fourier power over 5–60 cycles per detector in 0.1-cycle steps, bounded by Nyquist. The estimate uses counts alone. Agreement checks the simulated pipeline under the assumed model. The [Lean result](../young/theory/Optics.lean) addresses geometric bounds under assumptions. It cannot establish empirical validity, detector quality or correctness of this Rust executable.

## Milestone 2 · Portability and recovery

Add a second instrument adapter and replay an unchanged objective against two inventories. Demonstrate rebinding when equipment becomes unavailable and explicitly invalidate calibration on replacement. Extend the current in-memory, conservative scheduler with durable checkpoints and restart tests before connecting remote resources.

## Milestone 3 · AI-driven campaigns and evidence

Evaluate an external agent against the local baseline under identical measurement budgets. Require a recorded proposal, rejection reasons, revised proposal and independent validation before acquisition. Test whether the agent can adapt to a withheld capability change. Preserve negative results and separate any machine-checked claims from runtime checks. No external service or verification request is part of milestone 1.

## Milestone 4 · Physical validation

Require measured calibration data, hardware interlocks, uncertainty estimates, controls and independent experimental observations before drawing conclusions about nature. A physical deployment also needs authenticated resource ownership and device-specific recovery procedures.

### Recovery exercise implemented

From young/bench after building, choose a fresh checkpoint path. Run `node resume.mjs run.json 10 7 < objective.json` and then `node resume.mjs run.json`. The first process disconnects the detector at tick seven. The second verifies and replays the recorded prefix before continuing. A file holds one campaign and requires a single writer and the same build. Use a different path for a new run.

The fixed station has a separate Rust mount entry point and immutable geometry. Both adapters share the same optical simulator. Replacement restarts the sweep with a fresh calibration, preserving the interrupted trace and charging the lost exposure against the original budget. A second fault or insufficient remaining budget stops the run. Never replay commands against physical devices.

### External planner evaluation implemented

In young/bench run `node agent.mjs objective.json`. Read one JSON line describing the requested measurement and advertised inventory. Write one setup object per line to stdin. The lab replies with a rejection and updated capabilities or a terminal report. Three attempts maximum. Only setup values cross the boundary. An agent cannot replace the objective, command a device or change the budget. The local benchmark is simulated separately for comparison.

[Recorded exercise](../young/bench/challenge-result.json) uses proposals supplied by Codex during development. This is an open-book integration test. The changed inventory is withheld from the initial protocol message but visible in source. Replay from young/bench with

```sh
node evaluate.mjs '{"distance_mm":750,"separation_um":248,"slit_um":40,"pitch_um":100}' '{"distance_mm":990,"separation_um":248,"slit_um":40,"pitch_um":50}' < objective.json
```

The original setup failed before acquisition. The revised proposal and baseline converged on the only available geometry. Both exhausted 15,000 detections and missed the peak threshold at all three wavelengths. Completion means acquisition ended. This single fixture cannot rank agents or establish scientific accuracy.

### Offline evidence review implemented

Run `node review.mjs objective.json reference-setup.json < synthetic-pairs.json` in young/bench. The synthetic fixture deliberately includes a bad control and an offset at 650 nm. Use the same format for independent observations and mark their origin declared-physical. Keep raw acquisitions separately. Each source must identify one independent matched pair with both slits and a single slit, with total detected counts across both exposures. Use milliseconds on one clock and visibility (max − min) / (max + min) over the same preselected window. Report spacing in pixels, measured detector pitch and its standard uncertainty in micrometres.

The reviewer requires three pairs or more per wavelength, unique source identifiers, in-window calibration and a recorded interlock flag. It propagates the standard error of mean pixel spacing and independent pitch uncertainty in quadrature. Pitch uncertainty is shared across observations. Two standard uncertainties and a paired visibility comparison are screening heuristics. No inference about the law follows from passing them. Model uncertainty, geometry errors and correlated drift remain outside this screen.

The software cannot authenticate reported values, independence or interlock operation. There is no connected hardware. Physical deployment requires a named device interface, measured calibration, equipment-side enforcement, authenticated leases and independently acquired records.
