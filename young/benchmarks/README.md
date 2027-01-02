## Reproduction

From young/ with Python 3.12.16, Linux x86-64, libseccomp and requirements.txt,
run the following in a clean output directory. The commit identifies the source
used before the artifact commit. Keep the pin independently.

```sh
python benchmarks/run_full_demo.py --commit 7b3003e1af9dcfb9fd4288c82f8d4195b5c8cd43 --evaluate
python benchmarks/run_full_demo.py --verify 65881dbb9dfa5f5f34c29d9ae4c3ac897c505540da4d21f78e30e3bafc0d5e64
```

The declaration above the reproduction section is hashed in the original
trace. For byte reproduction use the exact source commit, including this
file at that revision. The trace stores a representative synthetic run.
evaluation.json aggregates the separate held-out comparisons. The information,
random and RMS policies tie on both pairwise tests. No superiority is established.
Noisy partial visibility and evolutionary selection scored 26/30 with four
inconclusive trials. The two-expression fixed baseline rejected every partial
case. Random mutation scored 19/30 with five confident errors. These controls
fail the target. The binning check uses an independently supplied synthetic pitch
standard. Graph optimisation and the virtual guard are deterministic fixtures,
not repeated independent experiments. The simulator itself supplies the finite
wave truth in the pairwise trials. An empirical conclusion requires independent
data. No Rust guard extension, formal solver refinement or live probe is claimed.
