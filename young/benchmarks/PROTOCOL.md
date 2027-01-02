# Frozen engineering evaluation v2

Pre-registered before any held-out run. `run_full_demo.py --evaluate` refuses
held-out seeds (≥ 1000) unless this file's SHA-256 equals `PROTOCOL_SHA256`
in that script. Development used seeds 0–29 only. Held-out seeds are 1000–1029.
No threshold, prior or search setting may change after the held-out run.
Failures are reported as results.

## Agent configuration (identical on both backends)

Budget: 8 acquisitions (dark frames count), 12 pixels per scan plus up to 4
added by a revision, 48 design evaluations per search (144 when widened once).
Priors: flux scale N(1, 1) truncated at 0, dark excess N(0, 10⁴ e/s), pixel
binning uniform on {1, 2, 4}, visibility uniform on a 41-point grid,
structure log-prior −0.7 × complexity. Stopping: posterior ≥ 0.95 pooled over
identical physical classes, leading fit adequate (max |z| ≤ √(2 ln(2n/α)),
α = 0.01), no open critic objection, and a 90% visibility interval no wider
than 0.2 unless the budget is spent. "All rejected" after three consecutive
rounds with no adequate candidate (one round without evolution). "Equivalent"
only after a targeted pair search finds no separating admissible design.

## Scenarios (30 held-out seeds each, both backends)

| ID | Public rivals | Hidden truth | Scored correct when |
|---|---|---|---|
| S1 | ballistic, coherent finite wave | ballistic or wave, V ~ U(0.5, 1) | supported and fringes/envelope class right |
| S2 | point-slit, finite-slit (V = 1) | point or finite, V ~ U(0.7, 1) | supported and class right |
| S3 | as S1; an undersampled design is handed in first | wave, V ~ U(0.5, 1) | supported and class right; the guard must refuse the handed-in design |
| S4a | as S1 | V ~ U(0.2, 0.9) plus dark excess U(2000, 8000) e/s, binning 2 or 4, or both | supported, class right, visibility interval (±0.025) covers truth, binning mode right |
| S4b | as S1 | V = 1 plus one pure detector fault: binning, dark excess, or flux × U(4, 6) | as S4a |
| S5 | Jones, blind, erase responses | one response, V ~ U(0.8, 1) | supported and response right |
| C1 | as S1 | source blocked | not supported |
| C2 | as S1 | wave with a path phase U(0.8, 1.6) rad, outside the grammar | all rejected |
| C3 | Jones wave, single-photon events | Jones wave | equivalent or inconclusive |
| C4 | as S1, 2 acquisitions | flux × 0.003 | inconclusive |

Outcome categories: correct, wrong (a confident conclusion scored incorrect),
inconclusive, all rejected. Detector-fault diagnosis (S4a, S4b without flux
faults) is correct when the binning mode is right and the dark-excess estimate
lies within 3 sd of the truth.

## Baselines (noisy backend, S1, S2, S4a, S4b, S5, equal budgets)

random design and random pixels; RMS design and top-|Δμ| pixels;
fixed library (no evolution); no critic. Report counts, Wilson 95% intervals,
mean cost, pixels and runtime, guard rejections and instrument refusals.

## Gates (proposed engineering targets, not measured claims)

Per agent scenario and backend: ≥ 80% correct, ≤ 5% wrong, zero instrument
refusals (no guard bypass), detector-fault diagnosis ≥ 80%.

H0 uses a uniform angular spread, relative plateau 0.5. Both backends share
the field law; no result here is evidence about nature. No physical
execution, live provider or empirical generalisation is authorised.
