# Physical Discovery Lab

**An open-source research platform for AI-led scientific discovery, formal verification and falsification-driven experimental physics.**

Physical Discovery Lab connects mathematical physics, Experiment-as-Code (EaC), autonomous experimental design and multiphysics simulation. Our goal is to enable AI scientists to formulate competing theories, design experiments that challenge them, and acquire reproducible evidence through formally assured experimental infrastructure.

**Research prototype:** virtual experiments and bounded active learning are implemented. Lean theory results are conditional on explicit assumptions. Aristotle software verification, unified verified execution and physical laboratory validation remain pending.

[Try the optical laboratory](young/bench/README.md) · [Engineering workbench](platform/workbench/README.md) · [Active discovery benchmark](platform/workbench/DISCOVERY.md) · [Research architecture](docs/FORMAL_LAB_PLATFORM_SPEC.md) · [Verification roadmap](young/REVIEW.md)

## Scientific mission

Mathematical consistency does not establish physical truth. Inspired by Popperian falsification and the distinction between mathematical possibility and physical admissibility in the Swampland programme, we aim to maintain a landscape of competing descriptions rather than privilege one theory in advance.

- **Mathematical possibility:** use Lean 4 and [Physlib](https://github.com/physlib-community/physlib) to formalise hypotheses and derive testable consequences.
- **Experimental admissibility:** use independently specified contracts and, prospectively, [Aristotle by Harmonic](https://aristotle.harmonic.fun/) to generate and verify critical experimental software.
- **Empirical selection:** use observations to challenge competing theories. Surviving theories remain provisional; formal proofs cannot establish empirical truth.

Our research direction is adversarial experimental design: maximise discriminatory evidence per unit of experimental resource, eliminate mathematically inadmissible candidates before acquisition, and preserve uncertainty and alternative explanations. A future physical experiment must obtain evidence from nature rather than from a simulator that already encodes the answer.

## Architecture

```mermaid
flowchart TD
    H[Competing scientific hypotheses] --> T[Lean 4 / Physlib: mathematical consequences]
    T --> A[AI scientist: discriminatory experiment design]
    A --> S[EaC specification]
    S --> X[EaC execution contracts]
    X --> O[EaC orchestration]
    V[Aristotle: proposed verification provider] -.-> S
    V -.-> X
    V -.-> O
    O --> L[Virtual laboratory / future physical instruments]
    L --> E[Observations, uncertainty and provenance]
    E --> H
```

The experimental infrastructure follows [Experiment-as-Code Labs: A Declarative Stack for AI-Driven Scientific Discovery](https://arxiv.org/html/2605.04375v1): specification, execution and orchestration. The proposed formal assurance layer is separate from scientific inference. A verified protocol is not proof that a physical hypothesis is true.

## What you can run today

| Capability | Implementation and scope |
| --- | --- |
| Virtual optical laboratory | Young's double slit, detector sampling, adaptive acquisition, calibration and fault recovery |
| AI-led experimental design | External proposal interface and deterministic replay; bounded Bayesian active learning in the heated-mirror benchmark |
| Experiment-as-Code | Declarative objectives, dependency-aware scheduling, resource accounting, instrument checks and evidence export |
| Mathematical physics | Lean/Physlib conditional optics and experimental-design theorems |
| System simulation | Rust signal graphs, feedback control, parameter sweeps and bounded optimisation |
| CAD and finite element analysis | Parametric solids, meshing, thermal and elastic studies, field visualisation |
| Circuit simulation | ngspice-based circuit studies |
| Multiphysics and co-simulation | Bounded electrical, thermal, mechanical and optical composition; reference OpenModelica, FMI, preCICE, Meep and OpenFOAM studies |
| Digital twins and scientific visualisation | Browser workbench, VTK fields and optional OpenUSD export |
| Formal software verification | Twenty prepared YDSE obligations; Aristotle proofs and executable refinement pending |

Native solver integrations are scoped examples and adapters, not a general-purpose replacement for industrial simulation packages. Numerical testing, mathematical proofs, software verification and physical validation are distinct.

## Scientific demonstrations

### Young's double-slit experiment

The first Experiment-as-Code case study investigates interference using a virtual laser, slit assembly, translation stage and detector. It includes invalid-design rejection, synthetic exposure checks, acquisition budgets, detector failure recovery and trace export.

The current optical simulator assumes a paraxial interference model. The next research milestone is a falsification-driven landscape of competing optical descriptions with explicit knowledge boundaries, independent experimental constraints and discriminatory observations. This extension is planned, not implemented.

- [Run the optical laboratory](young/bench/README.md)
- [Design challenges](young/DEMO.md)
- [Formal optical assumptions](young/theory/Optics.lean)
- [Verification handoff and acceptance criteria](young/REVIEW.md)

### Thermal interferometer and active discovery

The heated-mirror benchmark couples electrical, thermal, mechanical and optical models. A bounded Bayesian learner selects experiments using predictive disagreement, observes noisy synthetic intensities, updates competing displacement-law hypotheses and evaluates held-out predictions. The hidden simulator law is excluded from the learner's inputs.

See the [multiphysics benchmark](platform/workbench/MIRROR.md) and [discovery protocol](platform/workbench/DISCOVERY.md). This is a controlled model-selection benchmark, not a claim of novel physical discovery.

## Getting started

Clone the repository:

```sh
git clone https://github.com/Sudo-RR/physical-discovery-lab.git
cd physical-discovery-lab
```

For the browser optical demo, follow the [bench build instructions](young/bench/README.md), or obtain the young-lab.html artifact from the repository's [Actions workflows](https://github.com/Sudo-RR/physical-discovery-lab/actions).

For the local engineering workbench, use the [Ubuntu installation guide](platform/workbench/README.md). The core launch sequence, after installing the documented prerequisites, is:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install gmsh vtk numpy
cargo build --release --manifest-path platform/sim/Cargo.toml
python platform/workbench/server.py
```

Open http://127.0.0.1:8731 locally. Install optional native solvers only for the studies you need. The workbench is a trusted-local prototype, not a hardened public service.

## Formal verification and assurance

The YDSE handoff defines eight specification, six execution and six orchestration obligations. They cover sampling, coverage, arithmetic, instrument state, calibration, resource ownership and transition invariants. Independent acceptance tests and proof-review requirements are documented.

- [Specification contract](young/HANDOFF.md)
- [Execution contract](young/EXECUTION.md)
- [Orchestration contract](young/ORCHESTRATION.md)
- [Review and proof evidence requirements](young/REVIEW.md)

Aristotle is a proposed verification provider, not an established project partner. No Aristotle proof is claimed here. A proof must be independently checked, tied to the exact implementation and enforced at the actual runtime call sites before a component is labelled verified.

## Research roadmap

1. Obtain and independently review Aristotle-generated experimental software and proofs.
2. Integrate verified policy components into a unified YDSE campaign.
3. Build competing-theory landscapes and falsification-driven experimental benchmarks, with hidden simulator ground truth.
4. Generalise experiment composition, scientific inference and workflow optimisation.
5. Extend to independently validated physical experiments and pursue novel scientific results.

## Project documentation and contributions

- [Platform specification](docs/FORMAL_LAB_PLATFORM_SPEC.md)
- [EaC implementation plan](eac/PLAN.md) and [scheduler](eac/runtime.mjs)
- [External planner interface and evidence workflow](eac/PLAN.md)
- [Project briefings](docs/briefings/README.md)
- [Four-minute demonstration](docs/briefings/demo.md)
- [Verification case study proposal](docs/briefings/harmonic.md)

Contributions are welcome in formalised physics, proof obligations, experimental design, scientific inference, numerical benchmarks, solver adapters and reproducibility. Open an issue or pull request with explicit assumptions, tests and the scope of any correctness claim.

## Research foundations

This project builds on Experiment-as-Code, Popperian falsification, mathematical physics formalisation, Bayesian experimental design and open scientific computing. External projects and research traditions are credited as foundations, not represented as institutional affiliations.

**Our objective is to automate conjecture, deduction, experimental criticism and theory revision — not to encode a preferred answer and rediscover it.**
