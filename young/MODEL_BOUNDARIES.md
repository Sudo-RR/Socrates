# Synthetic detector boundary

The physical law uses equal rectangular apertures, common pairwise visibility
and a fully coherent on-axis reference of one. The incident rate parameter
is photons per micrometre per second at that reference. A pixel integrates
with midpoint quadrature. Conditional on dark current and exposure, the
pre-read count is Poisson with mean given by expected_pixel. The calibration
prior is uniform on the specified additive dark-current interval in electrons
per second. No marginalisation is performed here.

observe digitises the mean for isolation tests. Clipping this mean differs
from averaging clipped noisy observations. The likelihood is only for integer
pre-read electrons. Read noise and the digitised likelihood remain open.
LiveState defaults to unknown. No record permits hardware operation.

## Proposed Rust extensions and outstanding proof obligations

| Proposed check | Obligation before any promotion |
| --- | --- |
| Aperture geometry | Prove positive scales, non-overlap and checked integer arithmetic for all supported slit counts. |
| Propagation domain | Bound approximation error using full extent D = (N−1)d + a. D²/(λL) ≤ 0.1 and absolute pixel edge angle proxy ≤ 0.05 are provisional simulation cutoffs. |
| Sampling | Prove four samples per fastest period using full extent. Keep diagnostic traces excluded from precision decisions. |
| Sensor response | Check ADC bounds, exposure, independent damage limits, gain and dark-current calibration. Saturation alone cannot certify safety. |
| State | Require authenticated fresh calibration and alignment evidence before execution. Missing evidence stays unknown. |
| Refinement | Compare unit conversions and integration error with independent fixtures and connect the executable formula to checked declarations. |

`young_manifest` now implements the geometry, propagation-domain, sampling and
window checks for N = 1–3 and the polarisation modes as an **unverified**
extension that delegates to the reviewed crates. Its obligations are drafted in
`ARISTOTLE_RUNS.md` (not submitted). The existing Rust policy and formal evidence remain unchanged. These proposals
do not extend the authority of any previously verified contract.
