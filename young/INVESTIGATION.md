# Investigation journal v1

From young/ in a checkout, export and independently check the synthetic campaign.

```sh
pin=$(python3 investigation.py trace.json --commit "$(git rev-parse HEAD)")
python3 investigation.py trace.json --verify "$pin"
python3 -m unittest test_investigation
```

Keep the printed head separately with the reviewed source revision. The caller
supplies the commit. A digest checks integrity relative to that pin and cannot
authenticate a source. The exporter refuses to overwrite an existing file.
Reproduction assumes the same Python version and source inputs.

The SCHEMA registry in investigation.py defines v1 payloads. IDs are stable
within an investigation. Edges point to earlier inputs only. Each event hashes
its canonical contents including the previous hash, starting at the metadata
digest. Canonical bytes use Python sorted compact ASCII JSON without nonfinite
numbers. A replacement retires the old ID and all dependent records from active
use. Restore reconstructs the original campaign snapshot including historical
predictions. Use Journal.current for active views.

Origin is a declaration only. Proof references do not establish proof validity.
The trace grants no physical authority. Pass an independently retained packet
ID to import_packet and keep using handover.score for legacy review.

`Instrument` and `Agent` in investigation.py describe the closed loop:
agents.instrument.Instrument (capabilities, execute) and
agents.scientist.Scientist (run), which journals theories, searches,
critiques, guard decisions, observations, probes, posteriors and assessments
with parent links into one Journal. benchmarks/run_full_demo.py exports them.
