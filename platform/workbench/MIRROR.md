# Heated mirror integration benchmark

The Composition workflow uploads **heated-mirror**. Start with report.json for pass/fail and maximum absolute errors. A partial archive without a passing report is never a pass.

Run from platform/workbench on Linux after installing Gmsh, VTK, NumPy, ngspice and preCICE as in [CI](../../.github/workflows/composition.yml).

    cargo build --release --manifest-path ../sim/Cargo.toml --bin experiment-contract
    g++ -std=c++17 exchange.cpp -o exchange $(pkg-config --cflags --libs libprecice)
    python3 test_mirror.py
    python3 mirror_benchmark.py evidence

Use a fresh output directory. Open part.json in Solids or import any voltage plan into Experiment. STEP, MSH and VTU describe the bar and its mesh. The VTU scalar is position. The optical and temperature samples are in the trace files. Each plan passes through the Rust graph validator. The benchmark uses the circuit editor's ngspice compiler to generate unit.cir. The composition adapter scales that linear unit response by each drive voltage.

## What the comparison tests

The nominal 100 × 20 × 20 mm bar sets the expansion length from its meshed X extent. A buffered 1 kΩ, 250 µF low-pass drives a 5 Ω heater. The buffer prevents loading. The preCICE participants integrate ten 100 ms intervals for an insulated 10 J/K body. The bar expands by 10 µm per metre per kelvin. A 532 nm ideal Michelson detector reads that motion.

For each drive U in 0, 2, 4, 6 and 8 V, the independent reference uses V(t) = U(1 − exp(−4t)). Integrating V²/5 gives energy U²/5 times [t − (1 − exp(−4t))/2 + (1 − exp(−8t))/8]. Divide by 10 to get the temperature rise. Compute displacement using the nominal bar length and intensity using the double-angle identity.

Maximum absolute errors must stay within 2 mV, 0.1 mK, 0.1 nm and 0.002 normalized intensity. These regression tolerances allow for sampling and solver differences. They are not measured uncertainties. The dark-drive control must give zero heating and unit intensity within these limits.

This tests a synthetic one-way chain with a lumped thermal model and ideal readout. Geometry affects expansion only. No physical data, spatial thermal field, Rust refinement proof or Aristotle submission is involved.
