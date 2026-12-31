# From Physlib to an experimental decision

Physical Discovery Lab explores how an AI scientist could use formal physics to design, revise and eventually run experiments. It is an independent downstream project. The demonstration uses simulated observations.

- [Read the technical proposal for Harmonic](harmonic.md)
- [Read the design partner and investment brief](pilot.md)
- [Run the demonstration and inspect the evidence](demo.md)

## Which layer owns which claim?

| Layer | What it contributes | What must still be shown |
|---|---|---|
| [Physlib](https://github.com/physlib-community/physlib) | The upstream Lean physics library. The demo imports Physlib.Optics.Wavelength. | This dependency implies no endorsement or hardware validation. |
| [Local Lean theory](https://github.com/Sudo-RR/physical-discovery-lab/tree/344d084f750dd795a0351d3eff59b80209d3b5cf/young/theory) | Conditional sampling, detector coverage, intensity and exposure bounds. | Physical applicability and the completeness of assumptions. |
| [Experiment-as-Code](https://arxiv.org/abs/2605.04375) | The architectural source for specification, execution and orchestration. | The paper's physical deployment results do not transfer to this simulation. |
| [Virtual laboratory](https://github.com/Sudo-RR/physical-discovery-lab/tree/344d084f750dd795a0351d3eff59b80209d3b5cf/young/bench) | Search, checks, simulated observations, scheduling, recovery and an external proposal interface. | Unify the separate reference paths and validate against independent data. |
| [Aristotle](https://www.harmonic.fun/news/aristotle-rust-verification/) | Proposed verification tool for the Rust decision functions. | No returned proof exists for this project. Rust support alone does not establish a Lean refinement bridge. |

## How we would work with Physlib

Keep generic mathematics reusable. The lab pins [an upstream revision](https://github.com/Sudo-RR/physical-discovery-lab/blob/344d084f750dd795a0351d3eff59b80209d3b5cf/young/lakefile.toml) and adds its own optical definitions. The declaration Young.robust_design takes a Physlib wavelength and real apparatus dimensions. Device thresholds and the choice of units for other quantities are local assumptions.

A focused discussion with maintainers could ask whether general normalized aperture bounds and carrier periodicity belong in Physlib. First check for overlapping definitions and agree on names, units and assumptions. If invited, contribute generic results with proofs and tests. Keep vendor adapters, instrument policy and evaluation fixtures downstream. No upstream acceptance is implied.

## What AI-led discovery would add

Today an external agent can respond to rejected plans under a fixed objective. In a discovery benchmark the agent would also see a surprising observation, propose competing explanations, choose an informative follow-up under budget, then update its conclusion. A first challenge could withhold whether a discrepancy comes from detector offset or changed slit separation. Record the proposed discriminator before revealing the hidden cause. Compare against a fixed sweep on the same cases.

The first commercial question is whether an independent lab finds the admission checks valuable. The first verification question is whether machine-checked evidence connects the deployed decision to the scientific specification. These questions have different success criteria.
