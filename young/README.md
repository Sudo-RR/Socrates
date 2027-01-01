# Young’s double slit

**Start with the physical lab pack.** From this directory run
`cd bench && npm ci --ignore-scripts && npm run build` with Python 3.10+,
Node 22, Cargo and the Rust wasm32-unknown-unknown target installed.
Open `physical-lab.html` in a WebGL 2 desktop browser. It runs offline.
The original single-workbench entry point remains `young-lab.html`.

The landing page replays the [profile campaign](LANDSCAPE.md) on an orbitable
bench. Switch between full, half and zero contrast. Each selection explains
the assumption, its consequence and an independent measurement to try.
Select a different case to inspect the changed assumption, apparatus and
600 relative pixel means. Only identical setups get a reference overlay.
Rejected and unresolved records clear the screen and carry no prediction.
Case JSON exports the selected record, control and campaign provenance.

The 990 mm profile control and 1,800 mm handover proposal are separate.
The profile campaign has no measured data. The editable workbench
starts at the frozen proposal settings. Switching lab tiles keeps the workbench
session. Assembly, thermal and studio templates have their own state.
Handover downloads the original comparison, never a revised design.
Save assembly and studio changes with their own export controls. A new
comparison requires separate review. Nothing in the pack drives equipment.

[Start the one-minute demo and independent review walkthrough](DEMO.md)

## Three-layer simulated sweep

From young/ with Python 3.10+ and Cargo, run

```sh
python3 campaign_runner.py > sweep.json
python3 campaign_runner.py --fault interlock:2 > stopped.json
python3 campaign_runner.py --fault busy:1
python3 campaign_runner.py --budget 2999
python3 -m unittest test_stage3 -v
```

The private single-station runner compiles every design before dispatch. A failed
design rejects the batch. It sorts by nominal wavelength, preserving input order
within ties. Device masks represent a dedicated virtual bench. Faults use original
zero-based request IDs. Commands use lower endpoints and synthetic live readings.
Each exposure requires both execution checks and a successful transition.
The Rust trace records gate (ID, failure mask, allowance) and step (ID, old phase,
new phase, cumulative detections). Python replays authorized exposures through
the existing optical sampler. A stop preserves earlier observations. The default
case spends 3000 detections in order 1, 2, 0. The interlock case stops at 1000.
Replacement eligibility is tested separately. The runner never retries.

[Stage 3 evidence](young_dispatch/EVIDENCE.md) covers the standalone dispatch
library under its stated assumptions. Its release proof target is Rust 1.99.1.
The returned pin is 1.99.0. Run tests from young/ with your active compiler.
The combined binary, host decisions, termination and simulator remain outside
those proofs. Synthetic counts cannot independently validate wave optics.

## Reference runner

Run from this directory with Python 3.10+ and no dependencies.

```sh
python3 -m unittest -v
python3 lab.py cases/ready.json --seed 42 --out run.json
python3 lab.py cases/edge.json
lake update
lake exe cache get Physlib.Optics.Wavelength
lake build Young
```

The edge case deliberately exits 1. Exit 0 means a completed reference preview, 1 means rejection before simulation, 2 means invalid input or preview failure. Use a fresh output path and check the exit code. The JSON record contains the input, seed, worst-case ratios and, on acceptance, a detector histogram. Counts are conditional on hitting the active detector. The local preview never controls real instruments.

## What the checks mean

Assume coherent illumination, identical rectangular slits, a centred detector and the paraxial far-field model. With wavelength w in nm, distance L in mm and separation d in µm, fringe period F = wL/d in µm. The unit factors cancel. The design requires F ≥ 4p and 5F ≤ W for pitch p and active width W. These are project choices. They do not guarantee five visible fringes. The diffraction envelope can suppress orders.

Each interval is closed. The two tests use opposite extrema of F. The edge fixture passes at the lower endpoints but drops to 3.976 pixels per period at the worst corner. Near fails sampling, far fails coverage and ready passes both. The sampler uses the lower endpoints and draws positions with density proportional to sinc²(πay/(wL)) cos²(πdy/(wL)), with slit width a and detector coordinate y in µm, sinc(z) = sin(z)/z. It bins detections after sampling. It omits dark counts, loss and partial coherence.

## Evidence and handoff

The [Lean file](theory/Design.lean) covers monotonic propagation of the two integer inequalities. It uses Std alone. [Optics.lean](theory/Optics.lean) uses Physlib’s Wavelength to extend the integer certificate to continuous real apparatus values inside the tolerance box. It assumes the wavelength value is expressed in nm. It does not derive diffraction or verify Rust. Lean requires elan and network access on first build. The checks in lab.py use exact fractions and are independent of the intended Rust implementation.

See the [theory-to-code review and independent acceptance procedure](REVIEW.md). Use only the Stage 1 v3 archive containing [HANDOFF.md](HANDOFF.md) and pinned references after approval. Keep the original Rust and available proof evidence together. Compare the returned formal statements against each numbered requirement, run the same fixtures on Rust and check the operation arguments before connecting any runtime. Require a separate review for missing or conditional proofs. CI makes no Aristotle calls.

Architecture inspired by [Experiment-as-Code Labs](https://arxiv.org/abs/2605.04375). This is a standalone prototype.

## Interactive preview

Run `python3 preview.py` here and open the generated `preview.html` offline. Switch among four designs. Only the passing fixture generates a histogram. The display uses the Python counts and adds illustrative vertical jitter.

## Experiment-as-Code v1

Run from young/ with a fresh record path.

```sh
python3 eac.py --mock cases/ready.json --out ready-run.json
python3 eac.py --mock cases/edge.json --out edge-run.json
```

The [JSON Schema](design.schema.json) describes the design fields. The runtime additionally requires literal integers, unique keys, ordered intervals, separate slits and a whole number of reference pixels. The experiment type, operation order and thresholds are fixed in v1.

The Python reference checks the design before the first instrument call. Failed sampling or coverage produces a rejection record with zero operations (exit 1). Invalid input, simulation errors and existing output paths give exit 2. Success (exit 0) records the original design, seed, check results, operation arguments and histogram. Replay with the same Python version, design and seed. Counts are conditional on detector hits.

The [instrument interface](eac.py) separates execution from the CPU bench. The four ordered operations match [the Rust request](HANDOFF.md). The test adapter compares the complete operation list with the expected arguments before dispatch. This checks data consistency only. No Rust compiler, proof authentication or hardware dispatch is included. Every run is labelled unverified-mock and requires an explicit mock flag.

For a separate synthetic profile comparison including no interference, see [candidate admission](LANDSCAPE.md).
