# Closed-loop discovery benchmark

One offline command replays the full loop. Each investigation starts a separate
instrument process (`world.py`) that holds the hidden truth and faults and
re-checks every manifest with the Rust guard. The agent (`agents/scientist.py`)
gets the instrument pipe and the public rival theories, never the truth.

The loop:

1. Generate hypotheses.
2. The critic reviews the population.
3. Search designs under the guard and score them by expected information per unit cost.
4. The critic audits the chosen experiment, which is revised or stopped.
5. Compile the manifest.
6. Rust admission.
7. ADU observation.
8. Sandboxed probe.
9. Bayesian update.
10. Repeat, or stop by the rule in `PROTOCOL.md`.

## Reproduce

From `young/`, with Python 3.12, `requirements.txt`, libseccomp and Cargo:

```sh
(cd young_manifest && cargo build --release --locked --offline)
python benchmarks/run_full_demo.py --commit <source sha> --out /tmp/trace   # replay trace
python benchmarks/run_full_demo.py --out benchmarks --verify "$(cat benchmarks/replay_trace.pin)"
python benchmarks/run_full_demo.py --evaluate S1-particle-wave --seeds 0:30 --out /tmp/dev
```

Held-out evaluation (seeds 1000–1029, every scenario, both backends, plus
baselines) runs only on GitHub Actions in `.github/workflows/discovery-eval.yml`.
It refuses to start if `PROTOCOL.md` differs from its pinned hash.
`replay_trace.json` holds one representative seed (42) per scenario and backend.
Its head is pinned in `replay_trace.pin`, and the Observatory build pins the file
hash separately.

Live probe and critic modes need `SOCRATES_LIVE=1` and the user's own Anthropic
credentials (`ant auth login`, or set `ANTHROPIC_API_KEY`). They are capped by
`SOCRATES_LIVE_MAX_CALLS`, recorded in the journal, and never used by the
replay or the evaluation.

## Results

See `evaluation.json` and the table below, copied from the CI run named in the
commit that added them. The targets are engineering gates, not measured claims.
Failed gates stay reported.
