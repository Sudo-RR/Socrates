# Socrates

[![Build](https://github.com/Sudo-RR/physical-discovery-lab/actions/workflows/young.yml/badge.svg?branch=main)](https://github.com/Sudo-RR/physical-discovery-lab/actions/workflows/young.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/Language-Rust-orange?logo=rust)](platform/sim)
[![Lean 4](https://img.shields.io/badge/Theorem%20prover-Lean%204-2563eb)](young/theory)
[![Physlib](https://img.shields.io/badge/Mathematical%20physics-Physlib-2563eb)](https://github.com/physlib-community/physlib)

[![AI for Science](https://img.shields.io/badge/AI-Scientific%20Discovery-16803c)](platform/workbench/DISCOVERY.md)
[![Experiment-as-Code](https://img.shields.io/badge/Architecture-Experiment--as--Code-16803c)](eac/PLAN.md)
[![Multiphysics](https://img.shields.io/badge/Simulation-Multiphysics-16803c)](platform/workbench/README.md)
[![Formal Verification](https://img.shields.io/badge/Methods-Formal%20Verification-16803c)](young/REVIEW.md)

**[Start the YDSE investigation](docs/OBSERVATORY.md)** · Search rival explanations and experimental designs, inspect assumptions and rehearse a frozen comparison.

**[Start the interactive physical lab](young/README.md)** · Explore the 3D apparatus, run simulations and review the frozen experiment across twelve workflows.

**An open-source research platform exploring autonomous scientific discovery in physics.**

Mathematical physics · AI scientists · Formal verification · Experiment-as-Code · Multiphysics simulation · Autonomous laboratories

Socrates brings theory, computation and experimentation into a unified scientific research environment. Its mission is to enable artificial intelligence to formulate new physical theories, derive their consequences, design experiments that challenge them and acquire new knowledge from nature.

> Mathematics establishes what is possible. Formal verification establishes what is assured. Nature determines what survives.

[Scientific architecture](docs/FORMAL_LAB_PLATFORM_SPEC.md) · [Optical laboratory](young/bench/README.md) · [Engineering workbench](platform/workbench/README.md) · [Discovery benchmark](platform/workbench/DISCOVERY.md) · [Research roadmap](docs/RESEARCH_ROADMAP.md)

## A new architecture for scientific discovery

Socrates is built around three complementary layers of scientific inquiry.

| Layer | Foundation | Scientific purpose |
| --- | --- | --- |
| Mathematical possibility | [Physlib](https://github.com/physlib-community/physlib) and Lean 4 | Formalise competing theories, establish mathematical properties and derive observable predictions. |
| Experimental admissibility | Experiment-as-Code and [Aristotle](https://aristotle.harmonic.fun/) | Construct physically meaningful experiments and formally assure critical experimental software against explicit requirements. |
| Empirical selection | Nature | Challenge theories through observation, uncertainty-aware inference and reproducible experimentation. |

The AI scientist connects these layers through a continuous cycle of conjecture, deduction, experimental criticism and theory revision.

```mermaid
flowchart TD
    H[Landscape of competing theories] --> T[Physlib / Lean: mathematical consequences]
    T --> A[AI scientist: experimental criticism]
    A --> S[Experiment-as-Code specification]
    S --> X[Execution]
    X --> O[Orchestration]
    V[Formal assurance / Aristotle] -.-> S
    V -.-> X
    V -.-> O
    O --> L[Simulation or physical experiment]
    L --> E[Evidence and uncertainty]
    E --> R[Reject, revise or retain hypotheses]
    R --> H
```

## Scientific philosophy

### A landscape of possible physics

Inspired by the distinction between mathematical consistency and physical admissibility in the Swampland programme, the platform treats theories as competing descriptions rather than privileging an established answer.

Mathematical reasoning constrains the landscape. Explicit physical assumptions restrict admissibility. Experimental evidence discriminates between surviving theories. Multiple descriptions may remain viable.

### Falsification, not confirmation

Following Karl Popper's philosophy of science, the purpose of an experiment is to expose theories to potential refutation. The AI scientist searches for regimes where competing predictions diverge, maximising discriminatory evidence relative to experimental cost.

A theory that survives a test has not been proved. A failed prediction challenges the theory together with its auxiliary assumptions, instrument model and experimental conditions.

### Formal assurance

Formal verification is a foundation of trustworthy autonomous experimentation. The architecture separates scientific hypotheses from experimental contracts and the software that implements them. Proofs establish properties under explicit assumptions; observations determine empirical adequacy.

## The platform

The platform architecture unifies the following scientific and engineering capabilities.

| Domain | Scope |
| --- | --- |
| AI scientist | Hypothesis generation, theory comparison, adversarial experimental design, active learning and iterative scientific reasoning |
| Formal mathematical physics | Lean 4, Physlib, theorem proving, mathematical models and explicit assumptions |
| Formal software verification | Aristotle-assisted implementation and verification, proof obligations, counterexamples, refinement and independently checkable evidence |
| Experiment-as-Code | Declarative specifications, instrument capabilities, execution contracts, scheduling, resource allocation and recovery |
| Autonomous laboratories | Instrument control, calibration, interlocks, measurement acquisition and experimental campaigns |
| Multiphysics simulation | Optical, electromagnetic, electrical, thermal, mechanical and fluid models |
| Scientific computing | Numerical solvers, finite element analysis, co-simulation, parameter studies, optimisation and uncertainty quantification |
| Digital twins and CAD | Parametric geometry, meshing, virtual apparatus, scientific visualisation and interoperable scene representations |
| Scientific evidence | Raw observations, controls, uncertainty, provenance, reproducible analysis and experiment replay |

The [platform specification](docs/FORMAL_LAB_PLATFORM_SPEC.md) defines the architecture and engineering requirements. The [research roadmap](docs/RESEARCH_ROADMAP.md) and technical documentation track implementation and assurance status.

## Experiment-as-Code

The experimental infrastructure follows [Experiment-as-Code Labs: A Declarative Stack for AI-Driven Scientific Discovery](https://arxiv.org/html/2605.04375v1).

**Specification** expresses scientific intent independently of instrument implementation: hypotheses, objectives, constraints, controls and measurement requirements.

**Execution** translates intent into admissible instrument operations, respecting capabilities, calibration, state and safety contracts.

**Orchestration** coordinates dependencies, shared resources, experimental campaigns, recovery and evidence collection.

Formal assurance cuts across all three layers, providing a basis for trustworthy scientific automation.

## Open scientific computing

Socrates brings together established open scientific computing tools through a modular, local-first architecture.

| Technology | Role |
| --- | --- |
| Lean 4 and Physlib | Mathematical physics and formal reasoning |
| Rust | Simulation and experimental policy infrastructure |
| Gmsh and OpenCASCADE | Geometry and meshing |
| CalculiX and Elmer | Structural and thermal finite element analysis |
| ngspice | Electronic circuit simulation |
| OpenModelica and FMI | Dynamical systems and model exchange |
| preCICE | Coupled simulation |
| Meep and OpenFOAM | Electromagnetic and fluid simulation studies |
| VTK and OpenUSD | Scientific visualisation and digital scene exchange |

The [engineering workbench documentation](platform/workbench/README.md) describes solver integrations, supported studies and installation.

## Scientific case studies

### Young's double-slit experiment

A virtual optical laboratory for investigating interference, experimental design, detector sampling, calibration, acquisition and fault recovery. The case study connects mathematical optics to Experiment-as-Code and formal verification obligations.

[Optical laboratory](young/bench/README.md) · [Experimental challenges](young/DEMO.md) · [Mathematical theory](young/theory/Optics.lean) · [Verification contracts](young/REVIEW.md)

### Thermal interferometry and active scientific discovery

An electrical–thermal–mechanical–optical experiment that uses noisy synthetic measurements to discriminate between competing displacement laws. Bayesian active learning selects informative experiments and evaluates predictions on held-out observations.

[Multiphysics benchmark](platform/workbench/MIRROR.md) · [Discovery protocol](platform/workbench/DISCOVERY.md)

## Getting started

```sh
git clone https://github.com/Sudo-RR/physical-discovery-lab.git
cd physical-discovery-lab
```

Launch the [virtual optical laboratory](young/bench/README.md) or follow the [local engineering workbench guide](platform/workbench/README.md). Browser demonstration artifacts are available through [GitHub Actions](https://github.com/Sudo-RR/physical-discovery-lab/actions).

## Documentation

| Resource | Description |
| --- | --- |
| [Platform architecture](docs/FORMAL_LAB_PLATFORM_SPEC.md) | Scientific and engineering design |
| [Research roadmap](docs/RESEARCH_ROADMAP.md) | Implementation milestones and status |
| [Experiment-as-Code](eac/PLAN.md) | Experimental workflow and runtime |
| [Formal verification](young/REVIEW.md) | Proof obligations, acceptance criteria and assurance scope |
| [Engineering workbench](platform/workbench/README.md) | Simulation, solvers and installation |
| [Project briefings](docs/briefings/README.md) | Research and technical introductions |

## Contribute

Socrates welcomes researchers, physicists, mathematicians, formal methods engineers and scientific software developers. Contributions span mathematical formalisation, experimental design, verification, AI for science, simulation, instrumentation and reproducible scientific computing.

Open an issue or pull request to propose a scientific investigation, contribute a solver or strengthen the experimental and mathematical infrastructure.

External projects are technical foundations and integration targets, not claims of institutional partnership.

---

**Our mission is to automate the scientific method itself: conjecture, deduction, experimental criticism and theory revision.**
