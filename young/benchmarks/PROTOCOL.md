# Frozen engineering evaluation v3

Pre-registered before any v3 held-out run. `run_full_demo.py --evaluate` refuses
held-out seeds (≥ 1000) unless this file's SHA-256 equals `PROTOCOL_SHA256`
in that script. Development uses seeds 0–29 only.

**Held-out seeds are 3000–3029.** The v2 seeds 1000–1029 were run and inspected
(Actions run 53314131993), and review then guided development. They are no
longer an untouched test set.

v3 changes, all made before any v3 held-out run:

- saturated pixels enter the likelihood as censored tail terms;
- strict manifest schema validation at the instrument;
- assurance labels (formally covered or runtime checked);
- the agent can no longer reach the evaluator audit;
- bounded probe output;
- the outcomes "indistinguishable within searched domain" and "search exhausted" replace "equivalent";
- the guard-bypass gate is now measured by re-validating every executed manifest.

No threshold, prior or search setting may change after the held-out run.
Failures are reported as results.

## Agent configuration (identical on both backends)

Budget: 8 acquisitions (dark frames count), 12 pixels per scan plus up to 4
added by a revision, 48 design evaluations per search (144 when widened once).
Saturated pixels contribute log P(Y ≥ ceiling) at the fitted flux and dark
means. Priors: flux scale N(1, 1) truncated at 0, dark excess N(0, 10⁴ e/s), pixel
binning uniform on {1, 2, 4}, visibility uniform on a 41-point grid,
structure log-prior −0.7 × complexity. Stopping: posterior ≥ 0.95 pooled over
identical physical classes, leading fit adequate (max |z| ≤ √(2 ln(2n/α)),
α = 0.01), no open critic objection, and a 90% visibility interval no wider
than 0.2 unless the budget is spent. "All rejected" after three consecutive
rounds with no adequate candidate (one round without evolution). "Indistinguishable within searched domain" only when a targeted search of
2 × 48 designs for the top pair finds no admissible design separating them by one
standard deviation. It records the domain and budget and claims no mathematical or
observational equivalence. "Search exhausted" means no informative admissible
design was found and no such pair search succeeded.

## Scenarios (30 held-out seeds, 3000–3029, each on both backends)

| ID | Public rivals | Hidden truth | Scored correct when |
|---|---|---|---|
| S1 | ballistic, coherent finite wave | ballistic or wave, V ~ U(0.5, 1) | supported and fringes/envelope class right |
| S2 | point-slit, finite-slit (V = 1) | point or finite, V ~ U(0.7, 1) | supported and class right |
| S3 | as S1; an undersampled design is handed in first | wave, V ~ U(0.5, 1) | supported and class right; the guard must refuse the handed-in design |
| S4a | as S1 | V ~ U(0.2, 0.9) plus dark excess U(2000, 8000) e/s, binning 2 or 4, or both | supported, class right, visibility interval (±0.025) covers truth, binning mode right |
| S4b | as S1 | V = 1 plus one pure detector fault: binning, dark excess, or flux × U(4, 6) | as S4a |
| S5 | Jones, blind, erase responses | one response, V ~ U(0.8, 1) | supported and response right |
| C1 | as S1 | source blocked | all rejected, inconclusive or search exhausted |
| C2 | as S1 | wave with a path phase U(0.8, 1.6) rad, outside the grammar | all rejected |
| C3 | Jones wave, single-photon events | Jones wave | indistinguishable within searched domain (abstaining does not count) |
| C4 | as S1, 2 acquisitions | flux × 0.003 | inconclusive or search exhausted |

Outcome categories: correct, wrong (a confident conclusion scored incorrect),
inconclusive (any abstention: budget spent, search exhausted, or indistinguishable
where that was not expected), all rejected. Detector-fault diagnosis (S4a, S4b without flux
faults) is correct when the binning mode is right and the dark-excess estimate
lies within 3 sd of the truth.

## Baselines (noisy backend, S1, S2, S4a, S4b, S5, equal budgets)

random design and random pixels; RMS design and top-|Δμ| pixels;
fixed library (no evolution); no critic. Report counts, Wilson 95% intervals,
mean cost, pixels and runtime, guard rejections and instrument refusals.

## Gates (engineering acceptance targets on observed rates, not guarantees)

Per agent scenario and backend:

- ≥ 80% correct;
- ≤ 5% wrong, with the Wilson interval reported because one wrong in 30 does not bound the true rate below 5%;
- detector-fault diagnosis ≥ 80%;
- zero guard bypasses, meaning no executed manifest fails independent structural and Rust re-validation by the evaluator.

Also reported: abstention rates, paired per-seed comparisons with each baseline, and provenance (commit, workflow run, code and scoring file hashes, configuration, seeds, artifact hashes).

H0 uses a uniform angular spread, relative plateau 0.5. Both backends share
the field law; no result here is evidence about nature. No physical
execution, live provider or empirical generalisation is authorised.
