# Experiment composition contract

Run `cargo run --manifest-path platform/sim/Cargo.toml --bin experiment-contract -- --catalog` to inspect the initial typed catalog. Without arguments, the binary accepts a JSON experiment on stdin and returns a deterministic topological order or rejects the design.

```json
{"format":"lab.experiment/1","nodes":{"heater":{"component":"heater"},"body":{"component":"thermal_body"},"probe":{"component":"temperature_probe"}},"edges":[{"from":"heater","output":"power","to":"body","input":"power"},{"from":"body","output":"rise","to":"probe","input":"rise"}]}
```

This is a specification-layer prototype, not an execution engine. Engine labels indicate intended adapters, not arbitrary solver support. The existing reference studies remain independent. No parameters, materials, conversions, feedback, or solver scheduling are implemented here. Temperature differences are distinct from absolute temperature. No hardware authorization or formal verification is claimed.

Aristotle handoff candidates: prove accepted edges have identical physical types; each required input has exactly one driver; every dependency precedes its consumer; cycles are rejected; invalid identifiers and unsupported components fail closed. Preserve independent negative tests. No Aristotle submission without authorization.

Run `cargo test --manifest-path platform/sim/Cargo.toml --bin experiment-contract`.
