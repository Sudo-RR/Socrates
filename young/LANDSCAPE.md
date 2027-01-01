# Comparing predictions on one Young bench

1. Lean fixes conditional deductions. The optical period is an assumption in the existing spacing study.
2. The virtual lab varies the realisation. The question here is which spatial profile fits a fixed detector. A flat carrier is a legitimate answer. Run the offline B1 checks in admission.py before calculating a prediction. Only admissible records receive curves. Every status describes reference checks only. All formal implementation evidence is pending.
3. Independent measurements can later challenge any or all frozen predictions. Synthetic data cannot settle this question.

The shared apparatus limits follow the virtual rail, source and detector inventory. Calibration is a supplied assertion. Profile bounds define a finite demonstration domain in percent and micrometres. The sample counts identify supported quadrature settings without promising convergence. A rejected candidate falls outside this contract, which says nothing about its truth in nature.

Keep the existing 4 pixel / 5 period compile contract for coherent spacing and the stricter 8 / 8 selection policy for precision work. Neither applies universally to a profile comparison. Existing campaign restrictions on inventory, estimator bandwidth and resources still apply to that campaign. Never route these offline predictions to a driver. No execution or dispatch permission follows from admission.

Run from young/ with Python 3.10+ using python3 -m unittest discover. The comparison is additive and leaves the original bench unchanged. Revert the comparison modules together to remove it.

## Replay a campaign

Run `python3 landscape.py /tmp/profiles --seed 42 --extra 20` from young/ using a fresh directory. Open index.html offline. Keep campaign.json and its printed SHA-256 together. Extra draws are seeded detector offsets. Repeat on the same Python and math runtime for byte comparison.

The synthetic signal is sinc²(π a y / λL) times (1 + V cos(2π f d y / λL))/2, averaged at two opposite jitter positions and sampled at pixel midpoints within each subdivision. V and f use percentages. Absolute throughput, shot noise and numerical error certification are excluded. Zero visibility gives a diffraction envelope without a carrier. Rows 0–3 share one apparatus. Changes to the rail or wavelength are separate experiments.

The labelled fixtures in test_landscape.py are regression checks. They do not measure generalisation or B2 performance. Use fresh withheld cases for that comparison after proof review. Keep empirical observations separate from this synthetic export.

## Stage 1 comparison

Run `python3 landscape.py /tmp/rust-profiles --rust --extra 1000` with Cargo installed.
The adapter sends one batch to the release example. Rust supplies the status and
Python supplies reasons. Any mismatch, process failure or malformed reply aborts
export. The default remains the Python reference. Neither path authorizes hardware.

The library and evidence come from [the January 1 run](https://aristotle.harmonic.fun/projects/e2f9d141-2356-59e1-8c8e-d6d641087f54)
on 7e6a642. Consult the original download for Spec and SepLogic. The local
Bridge module copies Spec/YoungProtocol.lean lines 47–63, 170–172 and 230–257.
It derives optical guarantees from the natural-number contract, conditional on
that contract holding. The download omits the Rust proof bodies. Termination,
the mapping from executable code to those extracted definitions, the adapter,
the simulator and physical validity remain outside local proof replay.

The Young workflow runs unittest discovery (including offline Cargo tests on
Rust-equipped runners) and Lake. These checks never call Aristotle.

## Interactive explorer and benchmark

Run `python3 explorer.py > /tmp/young-explorer.html`.
Keep explorer.html intact as the template. The bench build embeds this report
beside Read proof. Both require Cargo, Python 3.10+ and the local Rust crates.
Export evidence downloads the frozen data for the three separate views.

* Predictions shows 13 fixed cases plus 12 seeded offset draws. Overlay the
  control only on identical setups. All profiles share the analytic envelope.
* Campaign replay runs four synthetic sweeps using the three policy crates.
  These observations are independent of the displayed candidate list.
* Benchmark uses 32 visibility, frequency and quadrature combinations crossed
  with nine prelabelled boundary and fault templates. Unsupported sampling
  alone remains unresolved. Sixteen distinct visibility/frequency pairs include
  zero visibility. Run `python3 benchmark.py > results.json` to inspect every row.

Pass-through is a deliberately unchecked baseline. The three injected faults
alter inputs to the Python reference only. This is deterministic regression
coverage, with correlated cases and no statistical generalization claim.
It does not test AI proposals, validate the physical model, replay Rust proofs
or measure the full scheduler. Reproduce on the same runtime and revision.
