# Can intensity measurements distinguish displacement laws?

The experiment uses the nominal 100 mm mirror fixture from the [benchmark](MIRROR.md). The learner sees one noisy final optical intensity per run. The simulator retains the actual expansion law, resistance, heated body and displacement traces for auditing. They are not inputs to the inference algorithm.

## Run and inspect

Build both release binaries, compile the preCICE exchange program and install ngspice as in the Composition workflow. Run from platform/workbench.

    python3 test_discovery.py
    echo '{"budget":10,"sigma":0.02,"seed":0}' | python3 discovery.py > discovery.json

The same request is available through Discovery in the local workbench. The Composition workflow runs the browser and includes its export in the heated-mirror artifact. Review history for candidate scores and posterior updates, models for the entire hypothesis set, holdout for predictive checks and runs for the corresponding plans and raw traces in training then holdout order.

## Protocol

This is finite Bayesian active learning. It requires no remote model, hardware or paid API. The hypothesis generator enumerates a stationary mirror and x(V) = A(V/6)^p with p in {1,2,3} and A from 300 to 650 nm in 5 nm increments. Each family starts with probability 1/4, split equally among its amplitudes. All candidates use the known 532 nm Michelson response. The goal is to identify the exponent under these assumptions.

At each step score the unused quarter-volt settings from 0.25 to 8 V by posterior variance of predicted intensity. Choose the largest disagreement, breaking ties by lower voltage. Run the selected plan through the Rust graph validator, ngspice, preCICE and reference optics. Add independent seeded Gaussian readout noise without clipping. Update log weights by minus half the squared standardized residual. Normalize and repeat until one family has at least 99% mass after four or more trials, or the budget expires.

Two extra trials at 3.25 and 6.75 V are reserved before training. Freeze the leading family's predictions, marginalizing over its amplitudes. Predictive variance includes detector noise. Support requires the training threshold and both observed residuals within three predictive standard deviations. An early budget stop without confidence is inconclusive. A confident model missing either check receives a holdout failure.

This is a synthetic model-selection exercise. The three-SD rule is a diagnostic for a mixture, not a calibrated confidence interval. Unmodelled effects, periodic aliases and grid spacing can mislead the posterior. The candidate laws are supplied by a fixed grammar. No open-ended theory generation, physical discovery or formal verification is claimed.
