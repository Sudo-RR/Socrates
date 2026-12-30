# Young’s virtual bench

From young/bench on Linux with Node 22, Python 3 and stable Rust via rustup:

```sh
rustup target add wasm32-unknown-unknown
npm ci --ignore-scripts
rustc --edition=2021 --test engine.rs -o /tmp/young-tests
/tmp/young-tests
npm run build
node --test campaign.test.mjs
npm test
```

Open young-lab.html offline in a WebGL 2 browser. The generated file embeds Three.js and WebAssembly. The browser test uses a Linux headless Chromium binary. No network calls or API credentials are needed at runtime.

## Demonstration

1. Choose At tolerance. A nominally plausible setup misses the four-pixel bound. Acquisition stays disabled.
2. Choose Ready and start a run. Zoom and rotate the apparatus. The display accumulates 10,000 hits, then compare the bars to the expected pixel counts. Export the JSON before changing any setting.
3. Repeat with one slit and with incoherent illumination. The fringes disappear. These controls share the same normalized envelope because the experiment fixes the detected count. Throughput is not modelled.

## Scope

Rust owns input bounds, the mock geometric checks, slit transmission model, propagation, pixel quadrature, seeded sampling and counts. The UI supplies bounded integer settings, schedules hits and renders data. The evidence panel accepts local JSON observation files up to 1 MB. Both comparison modes use the same geometry gate as the coherent reference. The fixed screen is 30 mm wide at its lower endpoint. The detector readout is one dimensional. Its vertical jitter and the moving wavefronts are schematic. The wavefront speed carries no physical units. Frame rate can limit acquisition speed.

The integer thresholds follow the [handoff](../HANDOFF.md). This educational simulator is independent of the future Rust protocol compiler. It does not execute a verified plan. No Aristotle calls, hardware controls or proof claims.

Switch between 3D bench, Theory and Verification without resetting the detector. Theory compares the selected Rust pixel probabilities with a normalized single-slit control. Verification evaluates the two geometric premises and lists the six pending Aristotle obligations. Its status is static and offline.
