# Physical Discovery Lab — formal experimental physics platform
Status: proposed architecture; documentation only. Normative MUST/SHOULD requirements apply to future implementation, not claims about current capabilities.

## 1. Mission
Build an open-source workbench for AI-automated and AI-led physical discovery: from mathematical theory and hypothesis through apparatus design, simulation, verification, controlled execution, evidence and revised hypotheses. Physlib is the upstream theoretical layer; this project is the experimental layer. Aristotle is a proposed provider of generated and formally verified software, not the scientific planner or an assumed partner. NASA-style assurance is an aspiration, not certification. No proof establishes that nature obeys a model or that a physical sensor is truthful.

Reference architecture: [Experiment-as-Code §3](https://arxiv.org/html/2605.04375v1). Existing [plan](../eac/PLAN.md), [review](../young/REVIEW.md) and [README](../README.md) remain the baseline. Existing synthetic Young campaigns, Rust instruments, JS scheduler, external proposal protocol and Lean geometric results must not regress. Existing V1–V8, E1–E6, O1–O6 remain pending until independently evidenced. Existing campaign and handoff policies have different thresholds; reconcile explicitly rather than silently changing them.

## 2. Product scope and reference systems
These are capability inspirations, not promises of full commercial parity or claims about current vendor releases.
| Inspiration | Required capability family |
|---|---|
| [Omniverse](https://developer.nvidia.com/omniverse) | scene graph, digital twins, asset composition, coordinate transforms, synchronized telemetry, interactive 3D, collaboration |
| [COMSOL](https://www.comsol.com/) | geometry, materials, physics interfaces, coupled PDEs, boundary conditions, mesh, studies, solver controls, convergence, field postprocessing |
| [Simulink](https://www.mathworks.com/products/simulink.html) | typed block diagrams, hierarchical subsystems, continuous/discrete signals, state machines, feedback, scopes, simulation clock, parameter sweeps |
| [LabVIEW](https://www.ni.com/en/shop/labview.html) | instrument drivers, virtual panels, acquisition, triggering, calibration, logging |
| [Physlib](https://github.com/physlib-community/physlib) | pinned Lean declarations, assumptions, dimensions and theorem provenance |
| [Aristotle](https://aristotle.harmonic.fun/) | provider adapter for proof obligations, verified implementation and counterexamples |

## 3. Architecture and trust boundaries
```mermaid
flowchart TD
 T[Physlib theory and assumptions] --> S[Declarative experiment specification]
 A[AI scientist / human] --> S
 S --> C[Typed experiment compiler]
 C --> V[Verification and assurance gate]
 P[Aristotle / local proof tools] --> V
 V --> O[Orchestration engine]
 O --> E[Execution guards and device adapters]
 E --> D[Digital twin or isolated physical hardware]
 D --> R[Evidence and uncertainty pipeline]
 R --> A
 C --> N[Numerical simulation and solver services]
 N --> R
```
UI, planner, imported assets, solver plugins and remote providers are untrusted. They MUST NOT bypass the compiler, approval policy or execution guard. The trusted computing base includes proof checker, reviewed refinement bridge, policy kernel, relevant compiler/runtime and hardware enforcement; document versions and assumptions. Separate simulation and physical credentials, namespaces and execution modes. Default simulation-only. No arbitrary generated code on a device.

## 4. Canonical project model
One versioned project manifest references immutable content-addressed artifacts. Stable IDs connect scene entities, block ports, equations, devices, proof obligations, measurements and runs. UI views are projections of this model, not independent sources of truth.
- TheoryRef: repository, commit, Lean toolchain, declaration, statement, assumptions, units, proof digest.
- Quantity: value or interval, SI dimension vector, display unit, uncertainty and provenance. Reject nonfinite values, incompatible units, invalid intervals and ambiguous coordinate frames.
- SceneEntity: stable ID, parent, transform, geometry/material refs, device binding, frame, collision metadata.
- DeviceCapability: typed commands, limits, calibration expiry, state, uncertainty, driver version, resource ownership.
- ModelGraph: typed ports, dimensions, causality, equations, sample rates, initial/boundary conditions, solver configuration.
- ExperimentSpec: hypothesis, objective, controls, acceptance criteria, required capabilities, budgets, allowed actions, stop conditions, approval policy.
- Plan: immutable input digest, dependency DAG, resource leases, bounded transitions, proof obligations, expected outputs.
- Evidence: origin (synthetic, imported, physical), raw data digest, calibration, timestamp, units, uncertainties, transformations, software revision, seed, trace.
- Claim: exact formal statement, assumptions, scope, source/compiled artifact digest, checker/version, result and replay instructions.
Schema migrations MUST be explicit and tested; unknown safety-critical fields fail closed. Canonical serialization and digest rules must be specified before interoperability.

## 5. Scientific command centre
Preserve the selected dark navy/blue design, IBM Plex typography and dense professional instrument-console hierarchy. Build dockable/resizable panels, saved layouts, tabs, command palette, keyboard shortcuts, searchable object tree, inspector, undo/redo for edits, contextual help, accessible focus and contrast. Separate edit, simulation, review and execution modes.
- Scene viewport: orbit/pan/zoom, orthographic/perspective cameras, grid, axes, scale, snapping, selection, transform gizmos, section planes, measurement tools, exploded views, instrument labels, field overlays, timeline playback. Optical rays and wave fields must be identified as representations with units and scale; false colour must have legend.
- Model canvas: draggable typed blocks, ports, wires, nested subsystems, parameter inspector, state charts, breakpoints, probes, validation diagnostics and graph-to-plan traceability. Invalid connections rejected; no decorative nonfunctional controls.
- Study workspace: geometry/materials, physics interfaces, boundary/initial conditions, mesh preview, solver selection, sweep/optimization setup, progress, residuals and convergence.
- Instrument workspace: live values, setpoints, calibration state, capability limits, interlock status, command queue, pause/abort, resource ownership, alarm history.
- Evidence workspace: synchronized plots, scopes, spectra, heatmaps, error bars, residuals, comparisons, raw/processed data table, import/export, experiment notebook, reproducible report.
- Assurance workspace: theory browser, exact Lean statements, assumptions, proof dependency graph, verification queue, counterexamples, code/proof diff, coverage of safety obligations, stale evidence warnings.
- AI workspace: hypothesis and proposal editor, alternatives, critique, rejected plans, evidence references, revision history, explicit approval. AI cannot self-approve changes to safety policy.
Every panel MUST read real model state. Empty/unimplemented features explicitly labelled. No fabricated telemetry, proofs or progress. Test at 1280x800 and 1920x1080, keyboard-only and narrow-screen read-only mode.

## 6. Geometry and digital twins
Use browser-first 3D (candidate Three.js or existing renderer), with a renderer-independent scene model. Support parametric primitives, apparatus catalog, transforms, constraints, alignment, picking, collision checks and scene variants. Separate visual meshes from physical geometry and collision geometry. Use glTF for initial asset exchange; evaluate OpenUSD via optional native conversion/service for composition, layers, variants and interchange. Do not require NVIDIA GPU or proprietary runtime. Evaluate FreeCAD/OpenCASCADE for STEP/IGES and parametric CAD, Blender for authored assets, Gmsh for meshing. CAD and Blender are optional authoring tools, not mandatory runtime dependencies. Imported assets need unit/frame normalization, size limits, license/provenance and sandboxed parsing. Never infer certified dimensions from a visual mesh.

## 7. Numerical multiphysics
Define solver plugin contract: capabilities, equations, domain, discretization, tolerances, input/output units, mesh, time grid, residuals, convergence, error estimates, failure states and reproducibility metadata. Start with analytic and CPU numerical optics; add ODE integration, scalar wave/Helmholtz and heat diffusion; then electromagnetic, mechanical and fluid adapters and coupled studies. Candidate integrations: SciPy, FEniCSx, PETSc, Gmsh, Elmer, OpenFOAM; evaluate licenses, deployment and benchmarks before adoption. No need to implement general FEM/CFD from scratch.
Support stationary/transient/eigenvalue studies, adaptive refinement, parameter sweeps, sensitivity, constrained optimization, restart, cancellation, comparison and field export. Coupling must define interface quantities, conservation, interpolation, iteration and convergence. Detect nonconvergence and unstable time steps; never label an unconverged solve valid. Verify analytic benchmarks, manufactured solutions, mesh/time refinement, conservation and tolerance sensitivity. Numerical verification and empirical validation are distinct from formal proofs. Use interval arithmetic or certified bounds where justified; do not claim all floating point solver outputs are proved.

## 8. Block diagrams and co-simulation
Typed directed multigraph with hierarchical reusable subsystems, signal dimensions, rates, continuous/discrete/event ports, integrators, gains, sums, filters, controllers, sensors, actuators, sources, sinks and scopes. Compile to deterministic execution schedule; reject unsupported algebraic loops or solve explicitly with convergence criteria. State machines have guarded transitions, timeouts, fault states and defined priority. Support fixed/variable step simulation, zero-crossing/event handling, multirate scheduling, deterministic seed and clock. Evaluate FMI/FMU import/export with sandboxed adapters; do not execute arbitrary imported native code by default. Distinguish simulation time from wall time and hardware clock. Benchmark oscillator, feedback controller and optical scan against independent analytic/numerical references.

## 9. Experiment-as-Code
Specification: declarative objectives, hypothesis, controls, uncertainty targets, resource/time budgets, capability constraints, pre-registered analysis and stop criteria. Compiler binds abstract instruments to inventory, validates units and feasibility, emits immutable plan and obligation set. Preserve intent across rebinding; reject infeasible designs with machine-readable reasons.
Execution: typed device adapters with explicit state machine, capability validation, readback, calibration validity, watchdog, interlock, timeout, safe-state transition, bounded retries, cancellation. Check at authorization and immediately before actuation; use atomic leases/state version to prevent check/use races. No retries of non-idempotent commands without reconciliation. Simulation and physical adapters implement same contract but separate authority.
Orchestration: DAG, exclusive/shared leases, resource calendars, priorities, dependencies, concurrency, deterministic scheduling baseline, checkpoint/restart, idempotency keys, durable event log, recovery and failover. Preserve consumed resources and invalidate calibration after replacement. Hardware restart reconciles actual device state; never replay actuation blindly. Prove or test deadlock/liveness only under explicit assumptions. Scheduling optimization must not weaken safety constraints.

## 10. Formal verification architecture
Assurance is a first-class release gate, not a badge.
1. Theory: import pinned Physlib definitions/theorems; show hypotheses and model domain. New theory contributions upstream only through normal community review.
2. Specification: validate units, domains, satisfiability and feasibility. Require nonvacuity witnesses and reject-all detection.
3. Refinement: relate concrete Rust data/operations to mathematical specification; prove scaling, rounding and interval correspondence. A separate Lean model is not evidence about executable code without a bridge.
4. Execution: prove allowed commands preserve invariants, bounds, state transitions, resource ownership and arithmetic safety for stated domain. Include malformed input and boundary cases.
5. Orchestration: inductive invariants for reachable states, no duplicate charging, dependency order, exclusivity, recovery and bounded resource use. State concurrency model and assumptions.
6. Integration: bind proofs to exact implementation and actual call sites; demonstrate no bypass. Treat unverified FFI, drivers, parser, scheduler, compiler and runtime explicitly.
Provider API: submit immutable request with exact claims, source, dependencies, budget and expected artifacts; poll; import result; independently replay supported proof artifacts; record cost and counterexamples. No automatic paid calls. Existing free-credit restriction and explicit authorization apply. Local checker and mock provider supported. No provider response alone closes an obligation.
Statuses: not requested, queued, pending, proved/replayed, counterexample, timeout, unsupported, stale, tested-only, assumed. Changes to source, assumptions or dependencies invalidate affected evidence. Reject weakened statements, admitted proofs or unreviewed axioms. Audit Lean axioms and proof dependencies against an explicit allowlist. Display verification scope per claim; no global verified label when only components are proved.
Acceptance: existing 20 obligations reviewed, independent tests in debug/release, proof replay where supported, mutation tests that weaken checks must fail, refinement and call-site integration review. Record unsupported proof tooling as a blocker rather than inventing a proof.

## 11. AI-led discovery and evidence
Planner receives theory, objective, inventory, previous observations and permitted actions; proposes structured experiments, controls, predictions and rationale. Independent validator and human policy gate approve before execution. Bounded autonomous loop: propose -> validate -> simulate -> verify applicable software -> authorize -> acquire -> analyze -> revise/stop. Separate experiment design agent from Aristotle implementation/proof agent. Use deterministic baseline and held-out capability/fault challenges; compare success, cost, rejected proposals, information gain and calibration under identical budgets. No automatic external calls by default.
Support hypothesis comparison, parameter inference, uncertainty propagation including correlations, controls, repeat measurements, residuals, outlier policy, confidence/credible intervals with assumptions, negative results and provenance. Prevent leakage between synthetic model and independent validation. Raw data immutable; derived data reproducible. Import CSV/JSON first, evaluate HDF5/NeXus/Parquet for larger data; export trace, data, model, proof manifest and report. Distinguish simulation, declared physical and authenticated physical origin. AI cannot alter raw data or retroactively change preregistered criteria without versioned disclosure.

## 12. Deployment, security and collaboration
Local-first CPU baseline; browser/WASM for interactive simulation, Rust policy kernel, optional isolated native solver workers via versioned API. Preserve existing static demo and CLI. No mandatory cloud, GPU or paid license. Later optional GPU/HPC workers, job queue, quotas, cancellation, resource telemetry and remote execution. Evaluate OpenUSD and solver dependencies via small spikes; record ADRs, license compatibility, SBOM and pinned versions. Use role-based access, separate author/reviewer/operator, signed run manifests, secret storage, audit logs, project snapshots, diff/merge, conflict detection, offline replay. Physical device gateway isolated, authenticated and least privilege; independent equipment interlocks, emergency stop and local operator approval. Threat model malicious planner, plugin, asset, stale proof, forged telemetry, compromised driver and replay. No physical connection until device-specific hazard analysis, calibration and independent review; no claim of safety certification.

## 13. PR-driven delivery plan
Each PR must contain working code, tests, docs, migration/rollback notes and explicit assurance scope. Merge in dependency order; parallelize independent adapters after contracts stabilize. No giant rewrite.
| PR | Deliverable | Depends | Pass gate |
|---|---|---|---|
| 1 | baseline inventory, ADRs, schema and fixtures | spec | existing demos/tests unchanged; schema rejects malformed inputs |
| 2 | canonical project store, units, IDs, provenance | 1 | round-trip, migrations, invalid units rejected |
| 3 | dockable command centre and shared state | 2 | browser tests, no fake controls, accessible layouts |
| 4 | 3D scene editor and apparatus catalog | 2 | transform/units round-trip, scene persists, YDS geometry |
| 5 | typed block editor and compiler | 2 | invalid connections/loops rejected; deterministic graph |
| 6 | simulation clock, scopes, ODE and optics plugins | 4,5 | analytic benchmarks, deterministic replay |
| 7 | geometry/mesh and PDE solver spike | 4,6 | manufactured solution and convergence report |
| 8 | EaC compiler and unified Rust policy interfaces | 2,5 | existing YDS paths use one plan contract; policy differences resolved |
| 9 | execution guard and virtual driver registry | 8 | unsafe commands blocked, fault injection, no bypass |
| 10 | durable orchestration, leases and recovery | 9 | concurrent contention, restart, budget and idempotency tests |
| 11 | theory/claim registry and proof provider adapter | 8 | pinned Lean replay, stale-proof invalidation, mock provider |
| 12 | Aristotle stage 1 integration | 11 | explicit authorization, reviewed V1–V8 or documented blockers |
| 13 | execution/orchestration proof integration | 10,12 | E1–E6/O1–O6 reviewed, actual call sites checked |
| 14 | evidence and scientific analysis workbench | 6,10 | raw provenance, uncertainty fixtures, replay |
| 15 | bounded AI scientist loop and benchmark | 13,14 | held-out fault challenge, no policy bypass, baseline comparison |
| 16 | coupled thermal/optical study and second experiment | 7,15 | convergence, reusable platform without YDS-specific core |
| 17 | CAD/OpenUSD/FMI interoperability spikes | 4,5 | documented round-trip limits and licenses |
| 18 | collaboration, worker isolation, release packaging | 15 | security tests, offline install, resource limits |
| 19 | physical gateway readiness review | 18 | independent hazard review; simulation-only until approved |

## 14. Release acceptance
First investor-grade release: one complete Young double-slit campaign from theory browser to scene/block model, simulation, plan, assurance gate, execution, plots and evidence export; invalid undersampling, excessive exposure, disconnect/recovery and alignment drift demonstrated. All views share state. Show exactly which claims are proved, tested or pending. Independent second experiment (e.g. damped oscillator with thermal or mechanical coupling) demonstrates generality before claiming multiphysics platform maturity.
CI: unit, integration, property, mutation, schema, browser, accessibility, visual regression, solver benchmarks, deterministic replay, proof checks, dependency/license and security checks. Establish measured CPU/memory/latency baseline on a documented commodity machine; provisional targets 30 FPS interactive viewport for reference scene, p95 UI interaction under 100 ms excluding solver work, cancellation acknowledgment under 1 s for local worker. Benchmark rather than claim these today. No regression >20% without reviewed rationale. Require no critical unresolved safety/security defect for execution release.
Definition of done: reproducible clean checkout, documented commands, real data-driven UI, versioned artifacts, tests and evidence linked to commit. Failures visible and actionable. No paid Aristotle usage or real hardware operation as part of this specification PR.

## 15. Non-goals and open decisions
Not a full replacement for commercial CAD/CAE, not a general-purpose verified PDE solver, not a certified physical lab, not a claim of autonomous discovery already achieved. Open decisions: scene renderer reuse, native CAD bridge, solver licenses, Rust proof/refinement tooling compatibility, durable storage and deployment model. Resolve by measured spikes and ADRs. Full commercial feature parity is a long-term program; prioritize the end-to-end verified vertical slice over superficial feature count.
