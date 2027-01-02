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
