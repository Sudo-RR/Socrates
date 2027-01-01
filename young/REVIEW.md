# From theory to executable experiment

1. **Theory.** Assume the paraxial period F = wL/d. The [Physlib theorem](theory/Optics.lean) uses Wavelength and real apparatus dimensions. It proves a conditional implication, not the optical law.
2. **Design.** Choose four pixels per period and five periods across the detector. These thresholds belong to the physicist. Independent closed intervals define a conservative uncertainty box. In the specified units nm × mm = µm², so integer products need no scale factor.
3. **Experiment as Code.** The JSON design supplies two endpoints per interval. The compiler must preserve both endpoints in a fixed four-operation plan. The Python runner remains a mock.
4. **Verification.** For stage 1 use the stage 1 v3 archive with [HANDOFF.md](HANDOFF.md) and Lean sources. Keep acceptance tests independent. Record the submitted revision, returned code revision, Aristotle run ID, credits used and proof evidence. Never commit credentials.

| ID | Check against returned formal statement | Status |
|---|---|---|
| V1 | Invalid domain or geometry implies None, including zero pitch | Pending |
| V2 | Some implies 4 pMax dMax ≤ wMin LMin, the sampling premise of Young.robust_design | Pending |
| V3 | Some implies 5 wMax LMax ≤ bMin dMin, its coverage premise | Pending |
| V4 | Both tests and valid inputs imply Some, excluding a reject-all program | Pending |
| V5 | Both accessors preserve the design, arguments and acquisition order | Pending |
| V6 | No panic or overflow for arbitrary u32 fields, including malformed intervals | Pending |
| V7 | First eligible design in the ordered intent search | Pending |
| V8 | Checked Rust refinement to the conditional optical guarantee | Pending |
| V9 | Exact three-way profile status with safe arithmetic | Pending |
| V10 | Status invariant across supported fringe alternatives | Pending |

V2 and V3 must hold over mathematical integers. Review the widening and units explicitly. The mapping to the Lean premises is currently manual. The parser, photon sampler and physical instruments remain outside the Rust proof.

## Independent acceptance

Inspect the returned source and manifest first. From young/ set CRATE to a clean copy of the reviewed dependency-free Cargo library. Use a fresh tests directory or check for filename conflicts.

```sh
set -eu
: "${CRATE:?set CRATE to the reviewed library directory}"
mkdir -p "$CRATE/tests"
test ! -e "$CRATE/tests/young_acceptance.rs"
python3 acceptance.py > "$CRATE/tests/young_acceptance.rs"
cargo test --offline --manifest-path "$CRATE/Cargo.toml" --test young_acceptance
cargo test --offline --release --manifest-path "$CRATE/Cargo.toml" --test young_acceptance
```

Require all 24 tests to pass in both profiles and all ten specification claims to have reviewed evidence against the same implementation. The interface-only CI check compiles tests without executing placeholder functions. Passing tests alone cannot establish any universal claim. Keep the mock label until integration is independently checked.

## Campaign verification queue

Run `python3 package_inputs.py` from young/ to produce three isolated archives in a new directory. No network access or automatic submissions. Keep the test files private to the review process. Record the Git commit, archive digest, returned revision, run ID, balance change and evidence per property.

| Order | Request within archive | Independent tests | Claims | Status |
|---|---|---|---|---|
| 1 | HANDOFF.md | generated above | V1–V10 | Pending |
| 2 | EXECUTION.md | execution_tests.rs | E1–E6 | Pending |
| 3 | ORCHESTRATION.md | dispatch_tests.rs | O1–O6 | Pending |

Start with stage 1 only after explicit authorization. Check the remaining free balance and billing settings before each subsequent decision. No automatic continuation. For later stages use the same acceptance commands with the corresponding Rust test file copied to the fresh young_acceptance.rs path instead of generating it. Reject extra dependencies, changed signatures, weakened claims and unreviewed assumptions. Missing evidence remains pending.

Before replacing the mock gate, compare returned Rust decisions to campaign traces. The host separately enforces stronger sampling and coverage filters, device availability, locking, calibration resets and state updates. The proposed functions are new Rust policy components. Proofs for them do not cover the existing JavaScript, the entire Rust simulator, the host integration or physical validity.

## Version 3 evidence boundary

Retire v1 and v2 archives. Each v3 archive carries one request, the Lean source files including the local bridge, Lean toolchain, Lake configuration with pinned Physlib revision and a digest manifest. Build the Lean project with the commands in the Young workflow. Record dependency resolutions with proof results. A digest checks identity, never proof validity.

For V7 test the chosen geometry and exact events. For V8 inspect the direction from Rust success to the actual hypotheses of Young.robust_design, including positivity, intervals and unit conversions. For E6 check the scaling from integer command values to real dose and charge. For O6 require a reachable-state argument over successive transitions. Matching test examples or a separate handwritten Lean model without a refinement proof cannot close these items.

Require an evidence table with the claim ID, exact formal statement, trusted assumptions, returned source digest, replay command, tool versions and outcome. Keep missing proof, timeout, unsupported bridge, counterexample and passing test distinct. Do not label any UI path verified until the reviewed code is linked and the call sites enforce the contract.

## Stage 2 integration

[Aristotle run](https://aristotle.harmonic.fun/projects/c06136b6-6b52-5359-a477-d793f047487d)
on 7e49226 returned young_execution. See young_execution/stage2_evidence.md.
Run `python3 -m unittest test_stage2` with Cargo in young/. The tests copy
the independent execution_tests.rs into a temporary crate and run both profiles.

Use run_mock with a snapshot callback as in test_stage2.py for simulated
acquisition checks. It reads the state once after setup, uses lower endpoints
and the plan event count, and requires both Rust checks before acquisition.
The host supplies honest live values and owns locking and counter updates.
Omitting the callback preserves the original unverified mock. The adapter,
the host and physical safety are outside the verification scope.

ExecutionBridge in theory/Bridge.lean uses the exact predicate text from
Spec/YoungExecution.lean in the download. It proves the equivalences and
conditional exposure bound. The executable-to-predicate proof is external.
Termination remains unresolved. The original evidence hashes refer to the
run inputs before adding the new bridge theorems.
