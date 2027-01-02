# Session-authored probes · S4a, held-out-style seed 2001, noisy backend

No API was called. The interactive Claude Code session (subscription) stood in for
the live model:

1. The loop wrote each probe request (`*.request.json`: ADU arrays, dark frames and metadata only) and carried on without a probe.
2. The session read only those files and wrote a `*.py` probe for each.
3. The loop was rerun, and the sources ran in the seccomp sandbox.
4. The hidden truth (`truth.sealed.json`) was opened only after the run ended.

What the session wrote:

- **Probe 1** found a dark level about 30× the declared one and no usable signal in the scan, so it proposed nothing.
- **Probes 2–4** share one general source. It fits flat, envelope-only and envelope-plus-fringe shapes to the pixel-averaged data, then proposes only the terms the chi-square drops demand. The session wrote it after reading requests 2–4; none of it was prewritten.

Outcome: finite-slit partial-coherence wave supported, V in [0.60, 0.65], binning 4,
against a truth of V = 0.621, binning 4 and dark excess 5750 e/s. Scored correct.

Limits: one investigation. A human-supervised session is in the loop, so this is not
an autonomous live agent inside the runtime. `journal.json` can be replayed with
`code_explorer.replay`. Rerun with
`python benchmarks/run_full_demo.py --session benchmarks/session_probes --scenario S4a-partial-coherence-faults --seed 2001`.
