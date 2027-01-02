# Simulator conventions

Both backends predict nominal ADU from pixel-integrated intensity. An agent
gets nominal predictions and arrays only. The evaluator owns the seed, backend
and injected faults. The noisy backend draws one independent fractional rail
perturbation per exposure and Poisson dark, stray and signal charge followed
by Gaussian read noise, saturation and ADC rounding. Binning changes active
width at each commanded scan centre, without changing stage coordinates.

Full extent D includes the outer slit edges. Far propagation requires
D²/(λL) ≤ 0.1, limiting the omitted aperture phase to π/40 radians.
Fresnel retains this phase by midpoint quadrature. Both require |x/L| ≤ 0.05.
Test tolerances apply only at the sampled points. No uniform error guarantee.
Illumination is normalised per topology to its untagged coherent peak.
The two simulators share their field law. Neither validates that law empirically.

## Instrument process

`benchmarks/world.py` is the evaluator-side instrument for the closed loop.
It runs in its own process and reads the hidden truth once, from a separate
descriptor. The agent channel accepts only `capabilities` and `execute`, and the
evaluator's audit leaves on another descriptor that the agent never holds. The truth is a
response (ballistic, Jones, blind, erase or null), an envelope, a visibility and
an optional path phase, plus faults: dark excess, binning, drift and a flux
scale. It rebuilds the apparatus from integer manifest fields, re-checks each
manifest structurally (`validate_manifest`) and then with `young_manifest` on its own
snapshot and budget. It executes only in simulation mode and returns ADU and
the assurance label only. Physical execution always fails closed. Integration samples of a binned pixel may reach |x/L| = 0.06; pixel
centres obey 0.05.
