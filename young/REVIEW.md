# From theory to executable experiment

1. **Theory.** Assume the paraxial period F = wL/d. The [Physlib theorem](theory/Optics.lean) uses Wavelength and real apparatus dimensions. It proves a conditional implication, not the optical law.
2. **Design.** Choose four pixels per period and five periods across the detector. These thresholds belong to the physicist. Independent closed intervals define a conservative uncertainty box. In the specified units nm × mm = µm², so integer products need no scale factor.
3. **Experiment as Code.** The JSON design supplies two endpoints per interval. The compiler must preserve both endpoints in a fixed four-operation plan. The Python runner remains a mock.
4. **Verification.** Submit only [HANDOFF.md](HANDOFF.md). Keep acceptance tests independent. Record the submitted revision, returned code revision, Aristotle run ID, credits used and proof evidence. Never commit credentials.

| ID | Check against returned formal statement | Status |
|---|---|---|
| V1 | Invalid domain or geometry implies None, including zero pitch | Pending |
| V2 | Some implies 4 pMax dMax ≤ wMin LMin, the sampling premise of Young.robust_design | Pending |
| V3 | Some implies 5 wMax LMax ≤ bMin dMin, its coverage premise | Pending |
| V4 | Both tests and valid inputs imply Some, excluding a reject-all program | Pending |
| V5 | Both accessors preserve the design, arguments and acquisition order | Pending |
| V6 | No panic or overflow for arbitrary u32 fields, including malformed intervals | Pending |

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

Require all 15 tests to pass in both profiles and all six claims to have reviewed evidence against the same implementation. The interface-only CI check compiles tests without executing placeholder functions. Passing tests alone cannot establish any universal claim. Keep the mock label until integration is independently checked.
