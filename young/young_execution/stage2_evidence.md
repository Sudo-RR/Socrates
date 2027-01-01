# Stage 2 evidence report: `young_execution` (EXECUTION.md)

Status: final for this run. 6 of 8 items proved (E1–E5 and the Rust-side part of E6); the E6 bridge to the uploaded Young.* theory and termination are unresolved.

Scope: Stage 2 only, virtual policy only. This report covers the pure decision
functions `guard` and `allow` in the delivered crate. It does not establish
calibration truth, physical safety, or correctness of the host. All limits are
fictional and all units synthetic.

## 1. Code identity

| File | SHA-256 |
|---|---|
| young_execution/Cargo.toml | 64cab44f3d926b5403868f13f604428daedc04b940d3d12be179f9ff876e871a |
| young_execution/Cargo.lock | e7b4729f19d7184d5ee79632004e92ad10778afe613d8a6fbacf15a1e39d2ae9 |
| young_execution/src/lib.rs | c371c0b2dfaeb8092dd442cf33c1987cdb1e9b4bf6563ec0071f6a0b2c324062 |
| young_execution/tests/policy.rs (tests only) | a1bb307926fe60910137a47b6fda843457ac540fe8a54a737403ba1cca0f1d26 |

Immutable reference files, re-hashed on delivery; all match manifest.json:

| File | SHA-256 |
|---|---|
| EXECUTION.md | 9735c9a34d5feeed761b0f7e767b51ee66ca51de2112f5d419272be344935644 |
| lean-toolchain | 8fb7c58358b1b6d48fcc33c9b1346e0b3e1e0fca517e1e3c0f8d36860b75c205 |
| lakefile.toml | 78b9a08d37154263cc32fffd18738c811740cacba25d5a8d58483723921b8e6b |
| theory/Design.lean | 4efa6ec0628d3b67afd742dd7641f944dcedac4cf96967bbed68af251660a766 |
| theory/Optics.lean | 222f34ca746cec85d88ab5b6ba330747b22ecb535952fa7e8dcb501c9e700860 |
| theory/Envelope.lean | b6ea14a328e5ecc719b9be1afca48f9ba558e4c87f9e9da8e2fd433f45781141 |
| theory/Protocol.lean | c61c348b455a1463a91ca49a95cf39e62f299907a9d08a8dec840831430bda29 |
| theory/Bridge.lean | 0a6bdf9653a56fa7d81a71d9d002424aeca805e2ed09b56b4e1695af029fa6df |

No reference file, threshold
or configuration was edited.

Crate: package `young_execution` 0.1.0, edition 2021, library only, no
dependencies, no features, `#![forbid(unsafe_code)]`. Public items: `Command`,
`Live` (exact derives and fields from EXECUTION.md), `guard`, `allow`, and the
bit-value constants `AUTHORIZED`, `DOMAIN`, `MECHANICAL`, `LIVE_FLAG`,
`MISMATCH`, `CALIBRATION`, `PEAK`, `DOSE`, `CHARGE`. Private helper:
`mechanical`.

## 2. Compiler settings

Formally verified build (accepted by the user):
- rustc 1.99.1 stable (58cf8f9c3 2026-10-13), LLVM 23.1.1
- target x86_64-unknown-linux-gnu, `--release` profile (opt-level 3)
- overflow-checks = on (set in Cargo.toml for both dev and release), so any
  integer overflow panics instead of wrapping
- panic = unwind, debug-assertions off, no features, lockfile used (--locked,
  --offline)

Separate executable test build (not proof evidence): cargo/rustc 1.99.0
(b940084d7 2026-09-28), same target, `cargo test --release` and `cargo test`
(dev profile, also overflow-checks on).

## 3. Field and unit mapping (E6)

| Rust field | Meaning / unit | Young.* argument |
|---|---|---|
| Command.w | wavelength, nm | — (domain 400..=700; compared with Live.wavelength) |
| Command.l | rail distance, mm | Mechanical `l` |
| Command.d | slit separation, µm | Mechanical `d` |
| Command.a | slit width, µm | Mechanical `a` |
| Command.power | peak input u, synthetic units | EnvelopeOK `u` |
| Command.divisor | attenuation divisor k | EnvelopeOK `k` |
| Command.ms | duration t, ms | EnvelopeOK `t` |
| Live.filter | installed attenuation divisor | must equal `k` (bit 8) |
| Live.wavelength | tuned wavelength, nm | must equal `w` (bit 8) |
| Live.dark | dark count | ≤ 2 (bit 16) |
| Live.remaining | remaining calibration, ms | in [t, 500] (bit 16) |
| Live.online/mounted/tuned/interlock/settled | station flags | all true (bit 4) |

`allow`'s `valid_for`, `spent`, `batch` count detections (calibration lifetime
in detections), distinct from `Live.remaining` (milliseconds). The host must
require both `allow(...) == true` and `guard(...) == 0` on the same live snapshot
before each simulated acquisition; neither function can check that.

## 4. Per-ID results

Kinds of evidence, kept distinct:
- **Formal (Rust):** a machine-checked proof about the compiled `young_execution`
  source (build in section 2). The trusted base is a formal model of the Rust code
  and of the relevant core-library behavior. These are partial-correctness results:
  they rule out any panic (and so, with overflow checks on, any overflow or
  wraparound) for every input, and give the stated result **whenever the call
  returns**. They assume only that each argument is a valid value of its Rust type,
  which every real call satisfies, and the standard environment bound (every Rust
  object is smaller than 2^56 bytes), which excludes no input here.
- **Tests:** `cargo test` in young_execution/tests/policy.rs (examples, maximal
  u32 values, and 2,000,000 pseudo-random edge-value comparisons per function
  against a u128 reference). Tests are not proofs.
- **Source inspection:** facts read from the source, not formally proved.

The formal statements are the published contracts in Spec/YoungExecution.lean
(line ranges below); their models are `allowStatusOK`, `allowBatchOK`,
`allowConditions`, `domainOK`, `mechanicalOK`, `envelopeOK`, `liveFlagsOK`,
`guardMask` in the same file.

| ID | Exact statement proved | Spec (Spec/YoungExecution.lean) | Status |
|---|---|---|---|
| E1 | For all bool online, mounted, tuned and u32 dark, valid_for, spent, budget, batch: `allow` does not panic; if it returns `true` then online ∧ mounted ∧ tuned, dark ≤ 2, 1 ≤ valid_for ≤ 100000, 1 ≤ budget ≤ 100000. | `allow_E1_spec`, lines 264–285 | Proved (conditional on return) |
| E2 | For all inputs: no panic; if it returns `true` then batch > 0 and the exact sum spent + batch ≤ valid_for and ≤ budget (equality allowed). | `allow_E2_spec`, lines 293–314 | Proved (conditional on return) |
| E3 | For all inputs meeting every E1 and E2 condition: no panic, and the result is `true` whenever the call returns. The totality part ("returns") is the open TERM item. | `allow_E3_spec`, lines 321–343 | Proved (conditional on return) |
| E4 | For all inputs, maximal u32 included: no panic, overflow or wraparound; the call owns and touches no caller memory; if some E1/E2 condition fails, the result on return is `false`. "No unsafe code": enforced at compile time by `#![forbid(unsafe_code)]` (source fact, not part of the proof). | `allow_E4_spec`, lines 352–373 | Proved (conditional on return) |
| E5 | For every `Command` and `Live` (arbitrary u32/bool fields): `guard` does not panic and, on return, yields exactly `guardMask cmd state`: 1 alone on a domain failure (w ∉ 400..=700, power ∉ 1..=1000, divisor ∉ {1,100}, ms ∉ 1..=500); otherwise the OR of 2 (Mechanical fails), 4 (some Live bool false), 8 (filter ≠ divisor or wavelength ≠ w), 16 (dark > 2 or remaining ∉ [ms, 500]), 32 (4u ≥ 2000k), 64 (4ut ≥ 50000k), 128 (8ut ≥ 30000k), every simultaneous combination included. 0 exactly when all checks pass. | `guard_E5_spec`, lines 386–404 | Proved (conditional on return) |
| E6 (Rust side) | For every `Command` and `Live`: no panic; if `guard` returns 0 then `envelopeOK power divisor ms` (1 ≤ u ≤ 1000, k ∈ {1,100}, 1 ≤ t ≤ 500, 4u < 2000k, 4ut < 50000k, 8ut < 30000k) and `mechanicalOK l d a` (100 ≤ l, l+20 ≤ 4000, 5 ≤ a ≤ 90, a < d, 100 ≤ d, d+4 ≤ 800). | `guard_E6_spec`, lines 413–434 | Proved (conditional on return) |
| E6 (bridge) | `envelopeOK`/`mechanicalOK` coincide with the uploaded `Young.EnvelopeOK`/`Young.Mechanical`, and `Young.charge_bound` and `Young.detector_exposure_bound` apply to accepted calls. | — | **Unresolved** (unsupported bridge) |
| TERM | Every call of `guard` and `allow` returns. | — | **Unresolved** (not formally verified) |

Notes:
- `mechanicalOK` and `envelopeOK` restate the uploaded definitions with the same
  conjuncts in the same order over natural numbers. The user confirmed they match
  theory/Envelope.lean. That identity is not machine-checked, because the uploaded
  theory files and their Physlib dependency cannot be part of the checked project.
- Intended bridge, not checked here: in a project that can build both this
  specification and the uploaded theory, `Spec.YoungExecution.envelopeOK u k t ↔
  Young.EnvelopeOK u k t` and `Spec.YoungExecution.mechanicalOK l d a ↔
  Young.Mechanical l d a` are expected to hold by `Iff.rfl`. Then, for an accepted
  call, `Young.charge_bound` gives (8·power/divisor)·ms < 30000 over the reals, and
  `Young.detector_exposure_bound` with peak = 8·power/divisor, t = ms and
  limit = 30000 gives `Young.intensity peak A F y * ms < 30000` for all A, F, y.
  The two projects use different Lean releases (v4.37.0-rc2 for the specification,
  v4.37.1 for theory/), so this composition is left to the user and stays
  unresolved.
- Termination: both functions are loop-free and non-recursive (source
  inspection). That is not a formal termination proof.
- Host obligations outside these functions: call `allow` and `guard` on the same
  live snapshot before each acquisition, with accurate flags and counters for the
  current station and prior station charges subtracted from the budget. Neither
  function can check this. No physical protection claim is made.

Test results (separate build, section 2): `cargo test --release` and
`cargo test`: 4 passed, 0 failed, in both profiles.

## 5. Replay instructions

1. Check the code identity: run `sha256sum` on the files in section 1 and compare.
   Check the reference files against manifest.json.
2. Build and test the crate (needs no network; there are no dependencies):
   ```
   cd young_execution
   cargo build --release --locked --offline   # with rustc 1.99.1 (e.g. `cargo +1.99.1` under rustup): the verified configuration
   cargo test --release --locked --offline            # tests (not proofs)
   cargo test --locked --offline
   ```
   Cargo.toml sets `overflow-checks = true` for both dev and release.
3. Check that the formal statements compile: follow Spec/BUILD.md. It builds
   Spec/YoungExecution.lean, Spec/Rust.lean and the public contract vocabulary
   (SepLogic/*.lean) with pinned public dependencies.
4. The machine-checked proofs that the compiled crate meets each contract were
   checked by Aristotle against the exact source above (Cargo.toml and
   Cargo.lock hashes as listed; lib.rs unchanged since). Each final proof
   depends only on the standard Lean axioms propext, Classical.choice and
   Quot.sound, and there is no `sorry` and no added axiom. The proofs are not
   part of the delivered files, so step 3 checks the statements, not the proofs.
