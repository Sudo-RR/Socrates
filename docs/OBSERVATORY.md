# Socrates · What makes the fringes fade?

Open the **young-lab** artifact from the [Bench workflow](https://github.com/Sudo-RR/Socrates/actions/workflows/bench.yml). Extract all files together and open **socrates.html**. The publication and search run offline. The twelve engineering and evidence workflows open in physical-lab.html with their own independent settings. Paper and repository links require internet access.

## Read the instrument panel

Start with the partial-coherence profile (case 02, V = 0.5). Choose a miniature curve to change the bench, synthetic detector, comparison and review together. Each miniature uses the same 600 linear pixel means as the expanded plot. The orbit and Investigation records reach all 25 cases. A blocked or unresolved case withholds the prediction.

The striped design bars are excluded geometries. Solid bars show RMS separation relative to the best admissible pair for the named rival. The separate discovery panel replays the archived closed-loop journal, not the bench. Choose an investigation (S1–S5 or a control) and a backend, then step through every journal entry in order. Each step is a hypothesis, a design search (scrub every candidate and its guard verdict), a critic objection, a Rust decision, an observation, a generated probe with its source, an Elo round, a posterior, pruning, or the stopping rule. The evaluator's disclosure of the hidden truth comes last and is labelled as revealed after the run. The provenance panel shows each entry's parents and digest. Changing the campaign does not re-run discovery. No model service runs in the browser, and the replayed probe is a template, not a live model.

The rendered Studio plate is a fixed illustration of case 00. It was generated from the Observatory scene exported through Three.js GLTFExporter and rendered in Blender 4.3 Cycles with area lighting. Component sizes, rays and aperture spacing are schematic. Use the interactive bench for the selected setup and the linear graph for numerical comparisons.

## Reproduce locally

Use Node 22, Python 3.10+, Rust and the wasm32-unknown-unknown target. From young/bench run

```sh
npm ci --ignore-scripts
npm run build
node --test observatory.test.mjs
node observatory/browser.cjs
```

## A five-minute investigation

1. Switch to Detector. The synthetic image shows square-root display brightness. Read quantitative relative means on the linear chart.
2. Choose case 01. The common diffraction envelope survives removal of the interference term. This limited rival does not encompass all particle theories.
3. Open Assumptions and probe detector registration. A displaced detector can change the profile without changing the propagation law.
4. Search designs for a phase-law rival. Compare rail length and separation across twelve configurations. Three exceed the travel envelope. The remaining nine are ranked by the RMS gap between pixel means. This criterion weights every pixel equally and assumes comparable noise. It measures separation, not statistical significance or truth.
5. Select a geometry. Cases 00–03 become a matched quartet. The other 21 cases retain their declared settings. Comparisons disappear across unlike setups. Restore the original quartet in Search designs.
6. In Policy replay, inspect a Rust sweep with a busy station or an open interlock. These build-time traces describe nominal point ranges, a separate coherent spacing contract and a 1,000-event budget. The profile checks precede replay. No physical driver is attached.
7. Inspect the source behind the mathematical claims in Lean evidence. Read [the assurance boundary](../young/LANDSCAPE.md) before attributing implementation correctness to an extracted specification.
8. Freeze a comparison under Test outcomes. Try missing evidence and a uniform background. The latter can reject all four models. The 0.02 cutoff is illustrative and chosen before rehearsal. Export the study before replacing it or closing the tab. The snapshot survives live selection changes but is neither signed nor tamper-proof. Real observations require a separately justified noise model and blinded acquisition.

## Research foundations and limits

| Work | Mechanism in this investigation | Scope |
|---|---|---|
| [Designing physics experiments with artificial intelligence](https://www.nature.com/articles/s41586-026-10898-6) | Explicit design domain, admission, simulation and ranking | Exhaustive finite search |
| [Agentic Exploration of Physics Models](https://journals.aps.org/prx/abstract/10.1103/xnqc-q6nt) | Session history, rival selection and [adaptive replay](../young/discovery.py) | Human-led, fixed proposals |
| [Socratic agents for autonomous scientific discovery](https://arxiv.org/abs/2606.26722) | Assumption probes, discriminating tests, inconclusive and all-rejected outcomes | Curated criticism |
| [Experiment-as-Code Labs](https://arxiv.org/abs/2605.04375) | Declarative designs, [Rust compile, guard and dispatch](../young/sweep/src/main.rs) | Virtual single station |

The closed discovery loop and all nine source papers are mapped in [CLAIMS.md](CLAIMS.md). No longitudinal field solver, live agent run or empirical discovery is claimed.

## Release review

Keep configuration, prediction, measurement and operational state distinct. Blocked cases must clear predictions. Each new investigation should state its model family, excluded alternatives, independent calibration requirements and evidence provenance. Preserve keyboard access and textual alternatives to 3D. The schematic apparatus uses original procedural geometry and exaggerated apertures. Plex and Three.js licences ship in the HTML.

Before a public release measure LCP ≤2.5 s, INP ≤200 ms, CLS ≤0.1, 30 FPS, case updates under 150 ms and the 10 MB offline budget on reference hardware. Evaluate WCAG 2.2 AA and ask independent readers to explain what would discredit each rival, identify a failed instrument check and distinguish a proved implication from an observation. These remain review targets.
