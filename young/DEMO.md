# Virtual bench demonstration

Build in bench/ following its README. Open young-lab.html and use **Design review**. This panel executes a separate deterministic reference experiment. The lower laboratory retains its original conditional photon sampling. Nothing in either view starts a hosted run.

| Attempt | Condition | Expected decision |
|---|---|---|
| Undersampled | 532 nm, 200 mm, 400 µm centres, 200 µm pitch | 266 µm spacing gives 1.33 pixels per period. No exposure. |
| Overexposure | 1000 virtual power units, divisor 1, 500 ms | Reject independent peak, dose and charge limits before exposing. |
| Corrected sweep | 100 virtual power units, divisor 100, 10 ms | 450, 532 and 650 nm in sorted order. Expected rounded electron totals 3204, 3722 and 2204. |
| Inject drift | Corrected sweep with a 350 µm position offset | Flag RMS residual over five electrons per pixel for review. |

Run `node demo.mjs` for the three JSON traces. Use `node demo.mjs --stdin` for one external proposal, for example

```json
{"request":{"waves":[650,450,532],"target":1600,"tolerance":500,"events":5000,"budget":15000},"proposal":{"power":100,"divisor":100,"ms":10}}
```

Target and tolerance are µm. The host owns the original request and equipment state. For this CLI an operator supplies the complete pair. An untrusted agent must only supply the proposal in a deployed integration. Commands can constrain setup with l, d and p. The local search accepts the first feasible geometry across tolerances. The existing agent.mjs evaluates the separate inventory challenge.

## Why an exposure can fail

All power and device limits are fictional. At input u and attenuation divisor k, peak irradiance is bounded by 4u/k. Dose multiplies that by milliseconds. A gain-normalized sensor produces two expected electrons per dose unit at a fully illuminated pixel. The three strict limits are 2000, 50000 and 30000 respectively. Pitch changes physical sampling. The toy gain model holds peak responsivity fixed. No absolute SI calibration, shot noise, sensor certification or human safety conclusion follows.

The browser evaluates 32 midpoints per pixel, rounds expected charges, and compares them with the aligned envelope. The RMS threshold is illustrative. Drift is injected into the observation only. An integrated full-frame intensity range cannot establish local fringe visibility. Budget is a cap on simulated counts, with a per-frame reservation. The emulator evaluates the frame before committing it. A real exposure cannot be undone this way.

## Trust boundary

The script uses the existing Rust/WASM apparatus for mounting, calibration, tuning and model spacing. Intent search, exposure, pixel charge and scheduling in this panel are JavaScript references. The three Rust contracts are unimplemented. Returned components must replace those decisions under independent replay before any end-to-end claim. A live planner, hardware readbacks, full scheduler verification, physical measurements and empirical validation remain outside this demonstration.

For a fixed host objective use `node proposal.mjs` in bench/. Read one JSON prompt, then send one proposal per line. The process emits structured feedback and permits up to three attempts, stopping after any committed acquisition. Try these lines in order.

```jsonl
{"power":100,"divisor":100,"ms":10,"setup":{"l":200,"d":400,"p":200}}
{"power":1000,"divisor":1,"ms":500}
{"power":100,"divisor":100,"ms":10}
```

No agent service is bundled. The browser uses presets. This command accepts a live external proposer over standard input. The campaign objective and instrument state remain under host control.
