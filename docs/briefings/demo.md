# Four-minute demonstration and evidence guide

Use the [reviewed snapshot](https://github.com/Sudo-RR/physical-discovery-lab/tree/344d084f750dd795a0351d3eff59b80209d3b5cf). It contains the PR 19 work. The instructions deliberately pin that revision so the demonstration remains reproducible across merges.

## Prepare before the meeting

On Linux with stable Rust via rustup, Python 3 and Node 22 or newer, run the following in a fresh checkout. No Aristotle account is required.

```sh
git clone https://github.com/Sudo-RR/physical-discovery-lab.git
cd physical-discovery-lab
git checkout --detach 344d084f750dd795a0351d3eff59b80209d3b5cf
cd young
python3 -m unittest discover
cd bench
rustup target add wasm32-unknown-unknown
npm ci --ignore-scripts
npm run build
node --test *.test.mjs
node demo.mjs > attempts.jsonl
```

Open young-lab.html. Keep attempts.jsonl available for questions. The browser runs presets. For the data-only protocol run node proposal.mjs and use the [three proposal lines](https://github.com/Sudo-RR/physical-discovery-lab/blob/344d084f750dd795a0351d3eff59b80209d3b5cf/young/DEMO.md). The CLI keeps one three-wavelength objective. The browser's first preset isolates 532 nm for explanation.

## 0:00–0:40 | Begin with a failed measurement

Select **Undersampled**. Ask whether a mechanically legal setup can still produce unusable measurements. At 532 nm, 200 mm distance and 400 µm slit separation the fringe spacing is 266 µm. A 200 µm pixel gives 1.33 pixels per fringe. Show the rejection and zero acquisition.

## 0:40–1:20 | Show the difference between design and permission

Select **Overexposure**. Open the command trace. Geometry can pass while instantaneous illumination, dose and expected charge each fail a different check. The constants are fictional. A real deployment would require trusted instrument data, independent controls and device-specific validation.

## 1:20–2:10 | Let the lab choose the apparatus

Select **Corrected sweep**. The request gives wavelengths in the order 650, 450, 532 nm. The reference groups them in ascending order and selects detector pitch for each. The expected rounded counts are 3,204, 3,722 and 2,204 in execution order. The last frame uses a different pitch. No conclusion about wavelength-dependent throughput follows from those totals.

## 2:10–3:00 | Show a result worth questioning

Select **Inject drift**. The simulated observation shifts 350 µm while the prediction stays fixed. The residual triggers review. Ask what follow-up would distinguish misalignment from a change in the optics. The current software flags the discrepancy. Autonomous diagnosis remains a proposed experiment.

## 3:00–4:00 | Show one thing the audience can inspect

For Harmonic, open [Optics.lean](https://github.com/Sudo-RR/physical-discovery-lab/blob/344d084f750dd795a0351d3eff59b80209d3b5cf/young/theory/Optics.lean) beside [V8](https://github.com/Sudo-RR/physical-discovery-lab/blob/344d084f750dd795a0351d3eff59b80209d3b5cf/young/HANDOFF.md). Ask what artifact would establish that the Rust compiler meets the theorem's hypotheses. For a lab buyer, ask for a real failed workflow to replay in shadow mode.

## Questions to expect

**Why would anyone pay for this over tests?** Tests are the baseline. A proof can cover untested inputs under its assumptions. A pilot must show that broader coverage changes decisions enough to justify the integration cost.

**Is the whole lab verified?** No. Lean checks conditional results. The three contracts contain 20 requested obligations. No Aristotle proof has been accepted. The separate adaptive campaign and exposure demo use different count models. Do not combine their results.

**Is the AI discovering physics?** The preset and proposal protocol demonstrate bounded experimentation. The observations are synthetic. Independent observations and agent-selected follow-ups are required for a discovery claim.

**What is reusable?** The separation of objectives, capabilities, admission rules and evidence. A second domain would still need new physics, device adapters, constraints and tests.
