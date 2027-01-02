# Aristotle Runs 4 and 5: prepared requests, not submitted

**Hold point.** Nothing in this file has been sent to Aristotle. Submitting either
run needs the maintainer's explicit consent for that action. Before any submission,
check the live credit balance, expiry and organisation (the earlier estimate of
about 357 of 500 free credits is stale and unchecked) and spend nothing paid. Until
evidence is received and reviewed, every operation below stays **unverified**. The
existing evidence (27 proved obligations, five unresolved) covers only the original
sources of `young_protocol`, `young_execution` and `young_dispatch`. None of those
files changed: `young_protocol/src/lib.rs` is still
`6ed65fd4fdaee77b3bc2ceddc96049393fb7fafa5ec19b10d2c93e845da8009a`.

What changed is that a new crate, `young_manifest`, now calls them as path
dependencies. It inherits `overflow-checks = true` in both profiles, as the verified
crates assume. Whether a verified crate keeps its proved properties when it is
linked as a dependency is part of the Run 4 review. Treat it as an assumption until then.

## Run 4 · specification checker

Sources to pin:

| File | SHA-256 |
|---|---|
| `young_manifest/src/lib.rs` | `ef475e8982e318aa184d2a5014b58ad1b8c3e688ed9f5e8794203728eeac25b3` |
| `young_manifest/src/main.rs` | `e8c27d606117925577b3e0ef5010256843b2979f6977b3b31d0f8845eaa7a994` |
| `young_manifest/Cargo.toml` | `9bd2f4a3014465491e8a01a1a4e2929772605e756cc8c32406fde9b1744a3126` |
| `young_manifest/Cargo.lock` | `bd408171a7a3cc0147a088b4a837b1ef7d77e3bc5b203557a0fc5b7d918d86dd` |

Request. Formally verify `specification`, `check` and `parse` in `young_manifest`.

1. **Soundness.** `check(m, s).admitted()` implies every clause below:
   - 1 ≤ N ≤ 3;
   - every scalar lies in [1, 10⁶];
   - a < d when N ≥ 2;
   - 10·D² ≤ λL, with D = (N−1)d + a;
   - 4·p·D < λL;
   - 2·max|x| + p ≤ 100·L;
   - angles are in {none, 0, 45, 90};
   - tags only when N ≥ 2;
   - 30000 mod p = 0 and 5λL ≤ 30000·d when N ≥ 2;
   - `young_protocol::compile` accepts the point design when N = 2 and the design is untagged;
   - `young_execution::guard` returns 0 and `allow` returns true on the same snapshot.
2. **Completeness.** The converse holds for every in-domain input.
3. **Arithmetic safety.** No overflow or panic for any `u32`/`i32` input, and `parse` rejects every line that is not 25 decimal integers in range.
4. **Termination** of every public function.
5. **Coverage labels.** `protocol = 1` exactly when the reviewed compiler was consulted and accepted; `2` exactly for operations outside it.
6. **Structural validation is outside Rust.** The full position list, shutter, schema and orchestration fields are checked in Python (`agents/manifest.validate_manifest`). Rust sees only the position count and max |x|. Moving the full manifest into the Rust line protocol is a Run 4 option.
7. **Refinement, open.** The Python manifest compiler (`agents/manifest.py`) emits the fields in this order with no float leakage. This needs a bridge argument, or stays unresolved.

Declared approximation applicability (far field, window) is a model-validity predicate, not hardware safety.

## Run 5 · execution and orchestration

Obligations for the instrument boundary, currently `benchmarks/world.py` in Python:

- every execution is preceded by `validate_manifest` and `check` on the **same** live snapshot (same-snapshot authorisation), and by `authorise_execution(…, "simulation")`;
- physical execution is refused unless the design is formally covered and an independent physical authority exists (none does);
- a refused manifest produces no observation and does not increase `spent`;
- `spent` increases by exactly the batch size of each admitted manifest (exactly-once accounting, assuming a single-threaded host);
- polariser and analyser modes, exposure and power budgets fail closed;
- dark-frame (shutter closed) manifests pass the same guard;
- state transitions never skip `check`.

This needs either a Rust port of the host loop or an explicit host trust assumption. Saturation is a readout limit, not a damage limit. Real sensor-damage limits need calibrated irradiance, device specifications and physical validation, and no software predicate here certifies a device.

## Not requested

The optimiser, inference, critic, probe sandbox and user interface are untrusted proposers checked by the small trusted checker above, so they do not need Aristotle. Their tests are not formal proofs.
