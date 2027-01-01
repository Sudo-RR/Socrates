# young_protocol: evidence table (HANDOFF.md stage 1, V1–V10)

Source: HANDOFF.md from Sudo-RR/physical-discovery-lab at commit 7e6a642e, with the supplied
v3 files. None of the supplied files were modified.

## 1. What was checked

| File | SHA-256 |
|---|---|
| `young_protocol/src/lib.rs` | `6ed65fd4fdaee77b3bc2ceddc96049393fb7fafa5ec19b10d2c93e845da8009a` |
| `young_protocol/Cargo.toml` | `56f571891b8326e8e486bcd1630f84b1b792ae4af74467fbda9640041b7f9c5d` |
| `young_protocol/Cargo.lock` | `1bf19f9e212f143510e625aed855b9629e6929aa637f6e46d36e174fe8a97402` |
| `young_protocol/tests/examples.rs` | `4c7029f11ed69f144da0f52f89b5562d20ff9486a85409bb075332ca4469f86b` |
| `HANDOFF.md` (supplied, unchanged) | `23897df8a88b92191cea39a8827b0406d861912cec7459829b1408273091a72e` |
| `lean-toolchain` (supplied, unchanged) | `8fb7c58358b1b6d48fcc33c9b1346e0b3e1e0fca517e1e3c0f8d36860b75c205` |
| `lakefile.toml` (supplied, unchanged) | `8eef6c9b2fc022c27f34b782960da90c6787c7e67a1829b59ae28d5623f9235c` |
| `manifest.json` (supplied, unchanged) | `71427225943d9f0190db52a83dae4fba83ef854e94dc18ad59b57efd364d2da9` |
| `theory/Design.lean` (supplied, unchanged) | `4efa6ec0628d3b67afd742dd7641f944dcedac4cf96967bbed68af251660a766` |
| `theory/Optics.lean` (supplied, unchanged) | `222f34ca746cec85d88ab5b6ba330747b22ecb535952fa7e8dcb501c9e700860` |
| `theory/Protocol.lean` (supplied, unchanged) | `c61c348b455a1463a91ca49a95cf39e62f299907a9d08a8dec840831430bda29` |
| `theory/Envelope.lean` (supplied, unchanged) | `b6ea14a328e5ecc719b9be1afca48f9ba558e4c87f9e9da8e2fd433f45781141` |

The crate is Rust 2021 with no dependencies, no `unsafe` code (`#![forbid(unsafe_code)]`),
no floating point and no I/O. `Cargo.toml` turns overflow checks on in both the `dev` and
`release` profiles.

## 2. Toolchains and build configuration

**Formal proofs** cover the library as built with:

```
rustc 1.97.0-nightly (f53b654a8 2026-04-30)
commit-hash: f53b654a8882fd5fc036c4ca7a4ff41ce32497a6
commit-date: 2026-04-30
host: x86_64-unknown-linux-gnu
release: 1.97.0-nightly
LLVM version: 22.1.4
```

* Target `x86_64-unknown-linux-gnu`, `--profile release` (`-C opt-level=3`), library only,
  no features.
* `-C overflow-checks=on` (from `Cargo.toml`), `panic = "unwind"` (the default), debug
  assertions off.
* Environment assumption (standard): every Rust object is smaller than 2^56 bytes.
* Specification language: Lean `leanprover/lean4:v4.37.0-rc2`. This is not the release in the
  supplied `lean-toolchain` (`v4.37.1`). The specifications are a separate project and do not
  import the supplied `theory/` files.

**Executable tests** (these are not proofs) were run with the stable toolchain:

```
rustc 1.99.0 (b940084d7 2026-09-28)
commit-hash: b940084d7eb6a299eb4bfeb8e34901bc051e7ac4
host: x86_64-unknown-linux-gnu
LLVM version: 23.1.1
cargo 1.99.0 (5f94df478 2026-08-27)
```

The nightly compiler was not installed where the tests ran, so no test run used it.

## 3. Replay

| What | Command (run from) | Outcome on 2027-01-01 |
|---|---|---|
| Executable tests, release profile | `cargo test --release` (from `young_protocol/`) | 7 passed, 0 failed |
| Executable tests, dev profile | `cargo test` (from `young_protocol/`) | 7 passed, 0 failed |
| Public specifications compile | follow `Spec/BUILD.md` (`lake update && lake build`) | builds |
| Formal proofs against the Rust code | checked by Aristotle; full build succeeded | see Section 4 |

The proofs that the Rust code meets each contract are machine-checked by Aristotle. They are
not part of the download, so replaying them is not possible here. What you can replay are the
published specifications (`Spec/YoungProtocol.lean`, `Spec/Rust.lean`, built as described in
`Spec/BUILD.md`) and the tests. Every checked proof uses only the standard logical axioms
(propositional extensionality, choice, quotient soundness). None uses `sorry` or any added
axiom. There were no timeouts, and no counterexample to any claim was found.

**Trusted base.** Each proof is checked against a formal model of the Rust code and the
relevant core-library behavior, under the build configuration in Section 2.

**Return-conditional results.** Every contract below says two things. First, no execution of
the call panics: with overflow checks on, this excludes integer overflow, wraparound, and
division or remainder by zero. Second, if the call returns, the result is as stated. None of
them proves that a call returns. Termination is the separate item T below.

## 4. Per-ID evidence

Status key:
* **PROVED**: machine-checked proof against the Rust code.
* **UNSUPPORTED BRIDGE**: not machine-checked, as agreed.
* **UNRESOLVED**: requested but not proved.

Line numbers refer to the published `Spec/YoungProtocol.lean`.

| ID | Rust function(s) in `src/lib.rs` | Public contract (lines) | Exact statement (summary) | Assumptions | Status |
|---|---|---|---|---|---|
| V1 | `compile` | `compile_domain_rejection_spec` (457–473) | For every `Design` whose fields are any `u32` values, `compile(d)` does not panic. If it returns: when `d` fails requirement 1 (`domain`, lines 86–93: every endpoint and scalar in [1, 10^6], each lo ≤ hi, `slit_um < separation_um.lo`, `pitch_um.lo` divides `width_um.lo`) the result is `None`, and a `Some` result implies `domain d`. | build (Section 2), 2^56-byte objects | **PROVED** |
| V2 | `compile` | `compile_sampling_spec` (481–497) | Same quantification. If it returns: `4·p.hi·d.hi > w.lo·l.lo` (exact integers) gives `None`, and `Some` implies `4·p.hi·d.hi ≤ w.lo·l.lo` (`sampling`, lines 98–100). | as V1 | **PROVED** |
| V3 | `compile` | `compile_coverage_spec` (505–521) | Same quantification. If it returns: `5·w.hi·l.hi > b.lo·d.lo` gives `None`, and `Some` implies `5·w.hi·l.hi ≤ b.lo·d.lo` (`coverage`, lines 105–107). | as V1 | **PROVED** |
| V4 | `compile` | `compile_acceptance_spec` (528–544) | For every admissible `d` (`domain ∧ sampling ∧ coverage`, inclusive), `compile(d)` does not panic and, if it returns, returns `Some(_)`. Together with V1–V3, a returned value is `Some` exactly when `d` is admissible. | as V1. "Admissible experiments succeed" in the sense of actually returning needs T. | **PROVED** (return-conditional) |
| V5 | `compile`, `Plan::design`, `Plan::operations` | `plan_fidelity_spec` (896–904), combining `compile_fidelity_spec` (552–568), `plan_design_spec` (578–616) and `plan_operations_spec` (628–652) | `compile(d)` returns `None` or `Some(plan)` with the plan holding exactly `d`. For any `Plan` holding `d` and borrowed as `&self`: `design()` does not panic and returns a reference to the plan's `design` field, holding exactly `d`, and the borrow can be given back, leaving the plan unchanged. `operations()` does not panic and returns exactly `[Source(wave_nm), Slits(slit_um, separation_um), Detector(distance_mm, pitch_um, width_um), Acquire(events)]` of `d` (`operationsM`, lines 128–132), with both bounds of every range preserved, and leaves the plan unchanged. | as V1 | **PROVED** |
| V6 | `compile` | `compile_no_panic_spec` (662–675) | For every `Design` with any `u32` field values, no execution of `compile(d)` panics: no overflow, no wraparound, no division or remainder by zero. The accessors' no-panic guarantee is part of V5; `select` is covered by V7 and `profile_status` by V9. | as V1 | **PROVED** |
| V7 | `select` | `select_spec` (687–710) | For all `u32` `wave_nm, target_um, tolerance_um, events`, `select` does not panic and, if it returns, returns exactly `selectM` (lines 199–204). That is `None` when the inputs are outside `selectInputsOK` (lines 139–141: w ∈ 400..=700, target ∈ 1..=30000, tolerance ∈ 0..=30000, events ∈ 1..=100000). Otherwise it returns the plan of `designOf` (lines 156–163) at the first grid point of `candidates` (lines 147–150: L ∈ [200,750,990,3000], then d ∈ [248,400], then p ∈ [200,100,50]) that `qualifies` (lines 190–192). A point qualifies when its design is admissible, `railOK L d 40` holds (lines 170–172), `precise` holds (`8(p+6)(d+4) ≤ wL` and `8(w+2)(L+20) ≤ 30000d`), and `onTarget` holds (`max(0,t−tol)(d+4) ≤ wL` and `(w+2)(L+20) ≤ (t+tol)d`). If no point qualifies, the result is `None`. | as V1. `railOK` is written from HANDOFF.md's description of `Young.Mechanical`; its identity with the theory's definition is part of the V8 bridge. | **PROVED** |
| V8 (Rust side) | `compile`, `select` | `theory_hyps_spec` (914–919), combining `compile_theory_hyps_spec` (718–735) and `select_theory_hyps_spec` (744–782) | Every `Some(plan)` from `compile(d)` holds exactly `d`, and `d` satisfies `theoryHyps` (lines 230–257) over ℕ. Every `Some(plan)` from `select` has its inputs in `selectInputsOK` and holds `designOf w ev L d p` for some grid point of `candidates`. That design satisfies `theoryHyps`, `railOK L d 40`, `precise` and `onTarget`. | as V1. Numeric representation: `u32` n ↦ n ∈ ℕ (identity on [0, 2^32)). Every product is evaluated exactly in `u64` after each factor is bounded by 10^6. The mapping from fields to theory variables is in the `theoryHyps` docstring. | **PROVED** |
| V8 (bridge) | n/a | none | A checked refinement from the Rust-side facts above to `Young.sampling`, `Young.coverage`, `Young.robust_design`, `Young.Mechanical`, `Young.Protocol.compile` and `Young.Protocol.compiled_period` in the supplied `theory/` files. The supplied theory files (and their Physlib dependency) could not be part of the checked project. | n/a | **UNSUPPORTED BRIDGE** (unresolved) |
| V9 | `profile_status` | `profile_status_spec` (795–810) | For every `ProfileInput` (every `u32` field any value including `u32::MAX`, `offset_um` any `i32` including `i32::MIN`, `calibrated` either value), `profile_status` does not panic and, if it returns, returns `profileStatusM x` (lines 314–316). That is `1` if any `profileOK` requirement fails (lines 293–306), whatever the sample count. Otherwise it is `0` for `samples` ∈ {16, 32, 64} and `2` for any other count. | as V1. "Totality" in the sense of always returning needs T. | **PROVED** (return-conditional) |
| V10 | `profile_status` | `profile_status_vf_substitution_spec` (852–884); companion `profile_status_vf_invariance_spec` (822–840), also proved | Take any two `ProfileInput`s that agree on all fields except `visibility_pct` and `frequency_pct`, with both pairs in domain (visibility 0..=100, frequency 50..=200, zero visibility included). Both calls do not panic and return the same status. The companion contract shows the status equals `coreStatusM (coreOf x)` (lines 367–369), a function of the other eleven fields only. No fringe count, optical period or expected signal is a premise. | as V1 | **PROVED** |
| T | `compile`, `select`, `profile_status`, `Plan::design`, `Plan::operations` | none | Every call returns. | n/a | **UNRESOLVED** (termination not machine-checked). By inspection only, not a proof: `src/lib.rs` has no loops and no recursion. |

## 5. Tests (not proofs)

`tests/examples.rs`, 7 tests, all passing with cargo 1.99.0:

* the HANDOFF acceptance example is accepted with exact design and operations;
* a short rail fails sampling and a long rail fails coverage;
* designs exactly at the thresholds pass;
* extreme inputs (`u32::MAX`, zero, `i32::MIN`) do not panic;
* zero visibility is admissible, and an unsupported sample count gives status 2;
* a `select` sweep over 400..=700 nm preserves the inputs.

These tests say nothing about the wider claims; only the proofs in Section 4 do. No empirical
claim about optics is made.
