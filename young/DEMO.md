# Can a validator admit a prediction with no fringes?

Build the [physical lab pack](README.md) and open `physical-lab.html`. Start with the optical bench, then open the discovery and handover tiles for the frozen comparison.
For the standalone presentation, use Python 3.10+ and Cargo from this directory.

```sh
python3 -m unittest discover -v
python3 explorer.py > /tmp/young-demo.html
python3 discovery_eval.py
```

Open the generated HTML offline. The views replay a frozen build. No model API,
Aristotle account or laboratory equipment is needed.

## One-minute walkthrough

1. **Predictions.** Compare zero visibility (teal) with the coherent control
   (amber). Both pass on the same apparatus. Select inadmissible and inspect the
   travel failure. Admission is independent of in-range visibility and frequency
   with the other fields fixed. The shared optical envelope remains an assumption.
2. **Campaign replay.** Select Interlock open. After 1,000 detections, guard
   mask 4 blocks the next exposure even though the batch budget allows it.
3. **Discovery.** Inspect the design scores and change the synthetic source.
   A stuck detector rejects all four candidates. This deliberately injected
   fault tells us to investigate the detector or models. It cannot identify
   which failed. In 40 simulated source trials, 23 yielded a matching single
   survivor and 17 were inconclusive. See [methods](LANDSCAPE.md).
4. **Benchmark.** Both validators agree with 288 constructed labels. This
   evaluates the contract, without establishing a performance advantage.
5. **Handover.** Save the separate review packet. A reviewer can compare
   independent observations against predictions frozen before data inspection.

## What Aristotle contributed

| Standalone library | Reported proved / open | Example | Evidence |
|---|---:|---|---|
| Design | 10 / 2 | V10 preserves status across supported hypotheses | [Report](young_protocol/EVIDENCE.md) |
| Execution | 6 / 2 | E5 combines simultaneous failure bits | [Report](young_execution/stage2_evidence.md) |
| Dispatch | 11 / 1 | O6 covers model induction and invariant preservation by a Rust step | [Report](young_dispatch/EVIDENCE.md) |

These counts are evidence records. One covers the mathematical sweep model.
The three runs reduced the observed free balance by about 143 credits.
See the reports for exact release builds and assumptions. Termination remains
open for each library. Two external bridges remain open. Local [Lean proofs](theory/Bridge.lean)
connect extracted predicates to optics conditionally. The original Rust proof
bodies are unavailable for independent replay. The host must provide truthful
state, enforce locking and propagate returned states. The combined host, optical
simulator, proposal quality and empirical accuracy have no such proof.

## Independent review protocol

Use **Download packet** or run `python3 handover.py > review.json`. Preserve the
packet, this source revision and its displayed packet ID in a dated independent
record before examining data. The digest is SHA-256 of the sorted compact Python
JSON representation of packet, with default ASCII escaping. Keep the exact file.
A digest alone proves neither timing nor origin.

Only the highest-scoring first setup is frozen. Later simulated choices depend
on simulated observations. No device adapter, command dispatch or hardware
authorization is included. A qualified lab must separately establish operating
safety, calibration, model suitability and measurement uncertainty. The
calibrated flag in the proposed setup is a required assumption. It certifies
nothing about an instrument. If any assumption fails, withhold comparison.

For one previously unseen batch, supply a JSON object with exactly these keys.

| Key | Required value |
|---|---|
| packet_id | Archived digest |
| setup | Copy packet.candidate.setup only if independently matched |
| origin | independent or synthetic |
| source | Nonempty data record identifier |
| calibration | Nonempty calibration record identifier |
| counts | 300 nonnegative integer bins, left to right, sum 120 |

```sh
python3 handover.py --score review.json observation.json "$ARCHIVED_ID" > comparison.json
```

Do not rescale, cherry-pick batches or retry until a model survives. The
nominal multinomial rule and three-look adjustment are in the packet and
[methods](LANDSCAPE.md). Calibration IDs and declared origin are unverified.
The script checks consistency only. Retain the raw data, scope limitations,
maximum gaps, threshold and inconclusive or all-rejected outcomes.
