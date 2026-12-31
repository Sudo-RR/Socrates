# lab-sim

Run from platform/sim with stable Rust.

    cargo run -- --catalog
    cargo run < examples/rc.json > rc.trace.json
    cargo run < examples/feedback.json > feedback.trace.json
    cargo test
    cargo build
    python3 check.py

The last command needs SciPy. It independently integrates the two fixtures and checks sampled switching decisions. Download simulation-traces from CI for the catalog and both traces.

## Create a study

Use lab.sim/1 with dt_s in seconds, steps intervals and a map of named nodes. Each node selects a registered model, supplies exactly its numeric parameters and maps each input port to a source node ID. Each node has a single scalar output. Fan-out is allowed. Names use up to 64 ASCII letters, digits, periods, underscores and hyphens. Use unique JSON keys. The catalog owns all units. No implicit conversions. Initial values have the output unit.

For example, insert a voltage amplifier into rc.json by adding this entry to nodes and changing filter.inputs.drive to amp.

    "amp":{"model":"gain","parameters":{"factor":2},"inputs":{"drive":"source"}}

This doubles the final voltage from approximately 3.161 V to 6.321 V. The load never affects the ideal source. These are directed signals, not conserving electrical junctions.

## Execution

The registry binds each model to a trusted compiled Solver. Implement validate and solve, plus initial for a stateful model. Register before running. See tests/runtime.rs for a minimal plugin. Rust plugins share process privileges. Project files cannot load binaries. Solver authors own schema consistency, physical domains, deterministic behaviour and solver version labels.

Petgraph schedules direct dependencies. Stateful nodes emit initial values at sample zero and use inputs from the previous sample thereafter. This permits sampled feedback. Instantaneous loops require an algebraic solver and are rejected. A trace contains N+1 samples per node at times i times dt_s, the project, model bindings and runtime version. Limits are 1 MiB CLI input, 256 nodes, 100000 intervals and one million scalar samples.

The RC model assumes constant drive per interval. The thermal model uses constant heating power, linear ambient loss and uniform temperature. Both use closed-form first-order relaxation in floating point. Expansion is free and linear. The thermostat switches at sample boundaries without hysteresis. Numerical resolution, realistic parameter ranges and model applicability remain the author's responsibility.

## EaC boundary

Specification is the project. Execution checks structure, exact unit labels, parameter domains and finite outputs. Orchestration schedules synthetic samples only. No instrument access, Aristotle calls, Lean evidence, calibration, authorisation or physical validation. The authoring store and existing benches are unchanged. The runtime does not import FMI, solve PDEs or execute legacy editor files. External engine adapters and verified Rust guards are separate work.
