# Optical design studies

The project editor is a simulation client. The browser never authorizes commands. A study is a draft, and a review packet is a request for independent evaluation. Neither is a proof, executable, credential or source archive. No external provider is called.

## Data contract

- `young.study/1` binds the existing objective to one rail setup and the platform scene. The laser is at x = 0 m, the mask at 0.25 m, and the sensor at 0.25 + L/1000 m for L in mm. Scene drawings use schematic dimensions. Only the known three entities, typed wavelength ports and theory reference are supported. Disconnected links may be saved but cannot generate a packet.
- `young.review/1` contains a copy of the draft, the existing host plan, design inputs for each wavelength, assumptions and **pending** claims. The three component rows group cross-cutting claims. They do not certify devices. Recompile from the draft before use. Do not accept a plan or proof flag from a file. Object key ordering supports stable comparison, not authentication.
- The survey reads metrics from a separate instance of the current Rust simulator. The host campaign filter uses at least eight pixels per fringe and eight periods and fewer than 55 worst-case minimum periods. The V2/V3 compiler thresholds remain four and five. The host also lacks a requested target spacing interval for V7. The packet therefore targets compile inputs, never an invented select result. Per-wave caps are maxima, not guaranteed counts.
- Synthetic agreement only checks a pipeline under its own model. A spacing sweep alone does not isolate interference. Use independently acquired matched controls and inspect calibration and systematic uncertainty in evidence review.

## Reserved Rust implementation

Aristotle owns future implementation and proofs of the component and experiment policies. Keep the three isolated [review stages](../REVIEW.md) unchanged.

| Boundary | Rust entry points | Additional integration evidence needed |
| --- | --- | --- |
| Source and mask | young_protocol::compile, young_execution::guard | measured wavelength, width, actuator bounds and live state refer to the same configuration |
| Rail and detector | compile, guard, allow | coordinate conversion, calibration, pitch, exposure and charge use the same revision and snapshot |
| Whole setup | compile, select | all waves satisfy the objective, controls and fixed geometry under the same inventory |
| Scheduling | young_dispatch::dispatch, advance, replacement | trace refinement, atomic resource ownership and budget preservation across faults |

The current handoffs do not prove experimental rationale in full. Before claiming fidelity require separate reviewed obligations for the Rust host, covering the following.

1. R1. Decoding preserves every typed quantity, interval and unit and rejects missing or unknown fields. Bind instrument identities and topology to the active configuration.
2. R2. For every accepted sweep, every requested wavelength occurs exactly once in the specified order. Prove the campaign thresholds in widened integer arithmetic and provide a successful witness. Reject disconnected, substituted or additional optical paths.
3. R3. Each batch references one frozen specification, site, calibration and command. Every successful collection has a matching authorization and one charge. Early stops must satisfy the declared stopping rule or record failure. Preserve cumulative cost on replacement.
4. R4. For a future controlled study, require matched treatment and control observations, identified raw sources, preregistered analysis, uncertainties and declared origin. Missing controls or missed targets must never yield a successful inference. This is an evidence completeness property. Independence, model choice and instrumentation still require scientific review.

Mutations must include a factor-of-1000 unit substitution, swapping two waves, skipping a guard, changing detector after validation, double charging and deleting a control. Recheck exact source, call sites, assumptions and proof artefacts on revision changes. Never treat passing fixtures as universal evidence.

## Regression and rollback

Run the existing bench build, then `node --test *.test.mjs` in this directory and `node --test platform/project.test.mjs` at repository root. The study tests exercise the original campaign compiler as an independent compatibility oracle. The new adapter does not migrate prior run files. Removing the studio entry point leaves the existing simulator and CLI independent of study files.
