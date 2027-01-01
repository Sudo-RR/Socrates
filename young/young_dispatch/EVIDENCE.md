# young_dispatch — Stage 3 evidence report (O1–O6)

This report covers the Rust library `young_dispatch` written for Stage 3 of
`ORCHESTRATION.md` ("Dispatch and recovery policy"). It lists the exact code identity, the
formal statements, one evidence record per obligation, the assumptions, the unresolved
obligations and the replay commands. It describes a virtual policy only: nothing here
claims physical safety or atomic hardware control.

## 1. Code identity

| File | SHA-256 |
|---|---|
| `young_dispatch/Cargo.toml` | `31c0bbf3bed8475f5b893977df087134556a097c5011b5699bebcbc111cd7ed9` |
| `young_dispatch/Cargo.lock` | `5c45946d78fc21d1d5358ea18f5bbdb0bb0d78372b6b595821f404f8322a57f7` |
| `young_dispatch/rust-toolchain.toml` | `515c80a149c1e927d497dbebc399e241822aa0197e8f778c21bf5c136c90afd2` |
| `young_dispatch/src/lib.rs` | `e04e814a7440c655cd2b10d4827f9c720d4225f5f963ef2e17d12adf70637b52` |
| `young_dispatch/tests/policy.rs` | `8c8ec015c5caee47c3d88f77f2cbcf0b2d0a89ee5b83c10bc07ab1dcdc82176d` |

* Rust 2021, no dependencies (`[dependencies]` is empty, `Cargo.lock` lists only the crate),
  `#![forbid(unsafe_code)]`, no I/O, no global or static state.
* `overflow-checks = true` in both the `dev` and `release` profiles; default
  `panic = "unwind"`.
* Public items: `State` (`src/lib.rs` line 13), `advance` (line 30), `dispatch` (line 98),
  `replacement` (line 111). Line numbers refer to the digest above.

Supplied inputs (unchanged; digests match `manifest.json`):

| File | SHA-256 |
|---|---|
| `ORCHESTRATION.md` | `4b4af56f45298a1c45e05e65634df7f47b6449aa2e80cbd94b0e2de79f3cca38` |
| `manifest.json` | `6dcfb250efa6aea7adafba40ba6536841de1a9f04a737c59d426121acf7c8eef` |
| `lakefile.toml` | `78b9a08d37154263cc32fffd18738c811740cacba25d5a8d58483723921b8e6b` |
| `lean-toolchain` | `8fb7c58358b1b6d48fcc33c9b1346e0b3e1e0fca517e1e3c0f8d36860b75c205` |
| `theory/Bridge.lean` | `a8958c4d2ae1e913a7cb146769db4de5d8244db75956d4124dcc066554536b8d` |
| `theory/Design.lean` | `4efa6ec0628d3b67afd742dd7641f944dcedac4cf96967bbed68af251660a766` |
| `theory/Envelope.lean` | `b6ea14a328e5ecc719b9be1afca48f9ba558e4c87f9e9da8e2fd433f45781141` |
| `theory/Optics.lean` | `222f34ca746cec85d88ab5b6ba330747b22ecb535952fa7e8dcb501c9e700860` |
| `theory/Protocol.lean` | `c61c348b455a1463a91ca49a95cf39e62f299907a9d08a8dec840831430bda29` |

The supplied `theory/` files, `lakefile.toml` and `lean-toolchain` were read as immutable
references. Stage 3 needs no bridge to them: the formal statements below do not import
them, and no axiom was added anywhere.

Formal statement files (published):

| File | SHA-256 |
|---|---|
| `Spec/YoungDispatch.lean` | `e1ec9a1958f264f36abec3e4fa6f40308936bb258074e30fbe1ccb7bd8f75d22` |
| `Spec/Rust.lean` | `9d42b05b757e26748ce6fc474907ae719ec23f914d0d58f366244db9f19162cd` |
| `Spec/BUILD.md` | `d44913785790150019a75d80371aa4b91827bc9094146ff5d4115759fb84ab41` |

## 2. Build that the proofs cover

| Item | Value |
|---|---|
| Crate / target | library `young_dispatch`, `x86_64-unknown-linux-gnu` |
| Profile | `release` (`opt-level` 3, `debug-assertions` off, `overflow-checks` on, `panic = "unwind"`) |
| Compiler of the verified build | `rustc 1.99.1 (58cf8f9c3 2026-10-13)` |
| Pinned / installed compiler | `rust-toolchain.toml` channel `1.99.0`; installed `rustc 1.99.0 (b940084d7 2026-09-28)`, `cargo 1.99.0 (5f94df478 2026-08-27)`, LLVM 23.1.1 |
| Lean release of the formal statements | `leanprover/lean4:v4.37.0-rc2` (see `Spec/BUILD.md`) |

You accepted the compiler difference (1.99.1 for the proofs, 1.99.0 pinned and installed)
and that the `dev` profile is covered by tests only.

**Trusted base.** The proofs are checked against a formal model of the code of the release
build above and of the relevant Rust core-library behavior (integer arithmetic with
overflow checks, bit operations, `Option`, and the panic entry points). They rely on that
model matching what the compiler produces for this build.

## 3. How to read the contracts

Every contract in `Spec/YoungDispatch.lean` has the same shape:

* It quantifies over **all** argument values of their Rust types (every `u32` in
  `0..2^32`, every `bool`, every `State` with `u32` fields). No contract assumes valid
  policy inputs.
* The call starts from no memory ownership and, on return, gives back only facts about the
  returned value. So the call needs and changes no memory that the caller can observe (no
  side effects).
* The call **does not unwind**: if it finishes, it returns normally. Because overflow
  checks are on, any overflow would unwind, so this also rules out every panic, overflow
  and wraparound.
* The contracts state partial correctness: they say what holds if the call finishes. They
  do not claim that it finishes (see §6).
* Models use exact natural-number arithmetic with no wraparound, and read bit masks bit by
  bit (`Nat.testBit`), independently of how the code computes them.

Public models and definitions used: `stepsDone`, `someRequested`, `requestedOnline`,
`requestedIdle`, `dispatchOK`, `replacementEligible`, `replacementModel`, `countSome`,
`TruthfulHistory`, `SweepState`, `sweepInit`, `sweepAccepts`, `exposeAllowed`,
`advanceModel`, `Charge`, `chargeOf`, `Reachable`, `SweepInv`.

## 4. Evidence records

Each record has one evidence ID. "Rust refinement" means a machine-checked proof that the
release build of `src/lib.rs` satisfies the contract. "Model theorem" means a
machine-checked proof about the independent model only. "Tests" are executable checks and
are not proofs.

| ID | Obligation | Formal statement (`Spec/YoungDispatch.lean`) | Kind | Outcome |
|---|---|---|---|---|
| E-O1 | O1: `dispatch` returns `true` only if every required step is done and some device is requested | `dispatch_O1_spec` | Rust refinement | proved |
| E-O2a | O2: `dispatch` returns `true` only if every requested device is online and none is busy elsewhere | `dispatch_O2_safety_spec` | Rust refinement | proved |
| E-O2b | O2 converse: whenever all O1 and O2 conditions hold (`dispatchOK`), `dispatch` returns `true` | `dispatch_O2_complete_spec` | Rust refinement | proved |
| E-O3 | O3: `replacement` returns exactly `replacementModel` | `replacement_O3_spec` | Rust refinement | proved |
| E-O3once | O3 "exactly once under a truthful history flag" | `replacement_O3_once_spec` | Rust refinement | proved |
| E-O4d | O4 for `dispatch`: all `u32` inputs, no panic/overflow, pure | `dispatch_O4_spec` | Rust refinement | proved |
| E-O4r | O4 for `replacement`: all inputs, no panic/overflow/wraparound, pure | `replacement_O4_spec` | Rust refinement | proved |
| E-O4a | O4 for `advance`: all inputs, no panic/overflow/wraparound, pure | `advance_O4_spec` | Rust refinement | proved |
| E-O5 | O5: `advance` returns exactly `advanceModel` | `advance_O5_spec` | Rust refinement | proved |
| E-O6rust | O6: arithmetic safety and the inductive step for the Rust `advance` from any reachable state | `advance_O6_spec` | Rust refinement | proved |
| E-O6model | O6: induction from `(0,0,0)` over successful model transitions | `sweep_model_induction` | Model theorem | proved |
| E-TERM | Termination of `dispatch`, `replacement`, `advance` | none | — | **unresolved** (accepted open gap) |

In the properties table these records are, in order: `dispatch.O1_steps_done_and_requested`,
`dispatch.O2_requested_online_and_idle`, `dispatch.O2_complete`, `replacement.O3_exact`,
`replacement.O3_once_truthful_flag`, `dispatch.O4_no_panic_pure`,
`replacement.O4_no_panic_pure`, `advance.O4_no_panic_pure`, `advance.O5_exact_transition`,
`advance.O6_trace_invariant_rust`, `sweep.O6_model_induction`,
`young_dispatch.TERM_termination`.

### E-O1 — `dispatch_O1_spec`
For all `u32` masks `required, done, requested, busy_elsewhere, online`: `dispatch` does not
unwind, and if it returns `true` then `stepsDone required done` (each of the 32 bits set in
`required` is set in `done`) and `someRequested requested` (some bit of `requested` is set).

### E-O2a — `dispatch_O2_safety_spec`
For all `u32` masks: `dispatch` does not unwind, and if it returns `true` then
`requestedOnline requested online` and `requestedIdle requested busy_elsewhere` (no bit is set
in both `requested` and `busy_elsewhere`).

### E-O2b — `dispatch_O2_complete_spec`
For all `u32` masks with `dispatchOK required done requested busy_elsewhere online` (all four
conditions above): `dispatch` does not unwind and returns `true`. Together with E-O1 and
E-O2a, `dispatch` returns `true` exactly when `dispatchOK` holds.

### E-O3 — `replacement_O3_spec`
For all `u32` `budget, spent, batch, wavelengths` and `bool already_replaced`: `replacement`
does not unwind and returns `replacementModel budget spent batch wavelengths already_replaced`,
which is `Some(budget − spent)` exactly when `already_replaced` is false, `budget ∈ 1..=100000`,
`spent ≤ budget`, `batch ∈ 100..=1000`, `wavelengths ∈ 2..=8` and
`batch × wavelengths ≤ budget − spent` (exact product; equality counts as covered), and `None`
otherwise.

### E-O3once — `replacement_O3_once_spec`
For all arguments as in E-O3 and every list `hist` of earlier `replacement` results such that
the flag is truthful (`TruthfulHistory hist already_replaced`: `already_replaced` is `true`
exactly when `hist` contains a `Some`): `replacement` does not unwind and its result `r`
(1) equals the O3 result, (2) is `Some` only if `hist` has no `Some`, (3) keeps the number of
granted replacements in `hist ++ [r]` at most one if it was at most one in `hist`, and
(4) is `Some(budget − spent)` whenever `hist` has no `Some` and the O3 conditions hold.
By induction over a call history in which the host always passes a truthful flag, at most one
replacement is ever granted, and the first eligible call grants it.
*Host assumption:* the flag is truthful. The function cannot check the history itself.

### E-O4d, E-O4r, E-O4a — `dispatch_O4_spec`, `replacement_O4_spec`, `advance_O4_spec`
For **all** argument values, maximal values included: the call does not unwind (no panic,
no overflow, no wraparound with overflow checks on), returns a value of its result type
(`bool`; `Option<u32>`; `Option<State>` with `u32` fields), and needs and changes no memory
that the caller can observe. "No unsafe code" is checked by `#![forbid(unsafe_code)]`,
which the compiler enforces for the whole crate.

### E-O5 — `advance_O5_spec`
For every `State` and all `u32`/`bool` arguments: `advance` does not unwind and returns
exactly `advanceModel s count budget cost eligible authorized same_wave`:
* `None` unless `eligible`, `count ∈ 1..=8`, `index < count`, `phase ≤ 3`,
  `budget ∈ 1..=100000` and `spent ≤ budget` (`sweepAccepts`); terminal phase-4 states are
  therefore never advanced;
* phases 0–2: only `phase` increments;
* phase 3: `None` unless `authorized` and `cost ∈ 1..=budget − spent` (`exposeAllowed`);
  otherwise `index + 1`, `spent + cost` (charged once), and phase 4 when `index + 1 = count`,
  else 2 if `same_wave`, else 0.

The public file also states `sweep_terminal_stuck` (a phase-4 model state has no successor);
this model statement is machine-checked too, and E-O5 transfers it to the Rust `advance`.

### E-O6rust — `advance_O6_spec`
Fix `count` and `budget`. For every state `s` with charge log `log` such that
`Reachable count budget s log` (reachable from `(0,0,0)` by successful model steps with any
host inputs), and for any host inputs `cost, eligible, authorized, same_wave`: `advance` does
not unwind (arithmetic safety), returns `None` exactly when the model step fails, and when it
returns `Some(s')`, `s'` is reachable with the log extended by this step's charge
(`chargeOf`) and satisfies `SweepInv count budget s' (log ++ chargeOf s cost authorized)`.

`SweepInv` says: `spent` equals the sum of logged charges; `spent ≤ budget` and
`spent ≤ 100000`; the logged charge indices are exactly `0, 1, …, index − 1` in order (exactly
one charge per completed index); every logged charge was authorized and costs at least 1;
`index ≤ count`; `phase ≤ 4`; `phase = 4` exactly when `index = count` and `index > 0`; any
state other than `(0,0,0)` was reached with `count ∈ 1..=8` and `budget ∈ 1..=100000`; and
every field fits in `u32`.

*Host assumptions (explicit):* the host starts the sweep at `State { index: 0, phase: 0,
spent: 0 }`, keeps `count` and `budget` fixed for the sweep, and feeds back the `State` that
`advance` returned. Under these assumptions, every state the Rust code can produce is covered
by `Reachable`, by induction over calls: the base case is `Reachable.init`, and the step is
E-O6rust. No assumption is made about `cost`, `eligible`, `authorized` or `same_wave`: the
result holds for any values. That a charge was *truly* authorized by both execution checks,
that `eligible` comes from `dispatch`, and that `same_wave` reflects a stable sort by
wavelength are host obligations, outside the crate.

### E-O6model — `sweep_model_induction`
For all `count, budget, s, log`: `Reachable count budget s log → SweepInv count budget s log`.
This is a statement about the independent model only; E-O6rust connects the Rust code to it.

### E-TERM — termination (unresolved)
The three functions contain no loops, recursion or calls other than overflow-panic entry
points, but this run does not prove that they finish. All contracts above are partial
correctness. You accepted this as an open gap.

## 5. Assumptions and scope

* The host holds its scheduler lock around each call, provides truthful snapshots (masks,
  flag, state) and updates leases and counters itself (from `ORCHESTRATION.md`).
* Host sweep assumptions as listed under E-O6rust; the truthful `already_replaced` flag
  under E-O3once.
* Standard environment: the results assume that every Rust object is smaller than
  \(2^{56}\) bytes, which holds in any x86-64 Linux user process. The functions allocate no
  memory.
* Out of scope, as the request says: whole-scheduler liveness, crash recovery,
  concurrency, atomic hardware control, physical safety of the optics or devices.
* Tests (`tests/policy.rs`, 6 tests: `dispatch_matches_bit_model_o1_o2`,
  `replacement_matches_o3`, `replacement_once_with_truthful_flag`,
  `advance_no_panic_on_edges`, `advance_full_sweep_o5_o6`, `advance_rejections`) pass in
  both `dev` and `release` with the installed 1.99.0 toolchain. They are executable checks,
  separate from the proofs.

## 6. Unresolved obligations and gaps

1. **Termination** (E-TERM): not proved; every contract holds only for calls that finish.
2. **Compiler difference**: the proofs cover the release build by `rustc 1.99.1`; the pinned
   and installed compiler is 1.99.0. The 1.99.0 build is covered by the tests only.
3. **`dev` profile**: the debug build (`opt-level` 0, `debug-assertions` on) is covered by the
   tests only.

No counterexamples were found.

## 7. Replay

From `young_dispatch/`, with the installed 1.99.0 toolchain:

```
cargo test             # dev profile, 6 tests
cargo test --release   # release profile, 6 tests
sha256sum Cargo.toml Cargo.lock rust-toolchain.toml src/lib.rs tests/policy.rs
```

Formal statements: follow `Spec/BUILD.md` to check that `Spec/YoungDispatch.lean` and
`Spec/Rust.lean` compile against the pinned dependencies. The proofs of the contracts
against the Rust code were machine-checked by Aristotle and use only Lean's standard axioms
(`propext`, `Classical.choice`, `Quot.sound`); they are not part of the download.
