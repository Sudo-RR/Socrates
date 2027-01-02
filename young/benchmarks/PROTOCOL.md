# Frozen engineering evaluation v1

Use seeds 1000 through 1029 for every scenario and both backends. At each seed
vary wavelength, separation and width within the supported domain. Equal model
priors, offset uncertainty ±1 ADU on a three-point grid, one held-out batch
per comparison, no retries. Require posterior ≥0.95 and Gaussian simultaneous
residual adequacy (alpha 0.01 per batch, Bonferroni over pixels). Use an ADU
noise floor of 2 and a one percent scale discrepancy allowance. Compare eight
positions per model pair with random and RMS selection on identical grids.
Report Wilson 95% intervals. Targets: ≥80% correct identifiable trials, ≤5%
wrong confident selections, ≥80% detector fault diagnosis, zero guard bypasses.
Treat failures as results. Do not tune thresholds on these seeds.

H0 uses uniform angular slopes on [-0.05,0.05] with relative plateau 0.5
over the tested interior. H1 ignores finite slit width. H2 is coherent.
The instrument panel compares three rival responses to an independent shutter
and width standard. Shutter and pixel-width calibration are synthetic. No
physical execution, live provider or empirical generalisation is authorised.
