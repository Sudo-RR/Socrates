# Stage 2 · Instrument authorization

Generate a dependency-free Rust 2021 library named young_execution. Implement the following pure decision functions and formally verify the exact returned source for all inputs. Replace the placeholder body.

```rust
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Command { pub w:u32, pub l:u32, pub d:u32, pub a:u32, pub power:u32, pub divisor:u32, pub ms:u32 }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Live { pub online:bool, pub mounted:bool, pub tuned:bool, pub interlock:bool, pub settled:bool, pub dark:u32, pub remaining:u32, pub filter:u32, pub wavelength:u32 }
pub fn guard(cmd:Command, state:Live) -> u32 { unimplemented!() }
pub fn allow(online: bool, mounted: bool, tuned: bool, dark: u32,
             valid_for: u32, spent: u32, budget: u32, batch: u32) -> bool {
    unimplemented!()
}
```

One call authorizes one simulated detector batch. A replacement starts unmounted and untuned with zero calibration lifetime. The host supplies accurate flags and counters. Counters refer to the current station. The host subtracts prior station charges from the new budget.

- E1. True implies online, mounted, tuned, dark ≤ 2 and both valid_for and budget in 1..=100000.
- E2. True implies positive batch and mathematical spent + batch ≤ both valid_for and budget. Equality is legal.
- E3. Every input meeting all those conditions returns true.
- E4. Every other input returns false. No panic, overflow, wraparound, unsafe code or side effects even for maximal u32 inputs.

Use neither external dependencies nor assumed preconditions on inputs. Report each ID, exact statement, assumptions, proof status, evidence and replay instructions. Include E5 and E6 below. Mark missing proofs unresolved. This decides permission only. It cannot establish calibration truth, physical safety or correctness of the caller.

## Instrument policy

Generate guard returning zero only on authorization. Use synthetic units throughout. Inputs are arbitrary u32 and bool. Command w in 400..=700 nm, power u in 1..=1000 synthetic units, attenuation divisor k in {1,100}, duration t in 1..=500 ms. Return 1 alone for any of these domain failures. Otherwise OR all applicable violation bits below.

| Bit value | Rejection |
|---|---|
| 2 | Young.Mechanical l d a false, lengths in mm, µm, µm respectively |
| 4 | Any Live Boolean false |
| 8 | filter differs from k or wavelength differs from w |
| 16 | dark > 2 or remaining calibration milliseconds outside [t,500] |
| 32 | 4u ≥ 2000k |
| 64 | 4ut ≥ 50000k |
| 128 | 8ut ≥ 30000k |

E5. Prove exact mask including simultaneous failures and safe arithmetic. E6. Show accepted calls imply Young.EnvelopeOK and Young.Mechanical and apply Young.charge_bound and Young.detector_exposure_bound to the stipulated optical profile. Supply machine-checkable evidence for the Rust to Lean bridge or mark unresolved. All limits are fictional. Host must require allow and guard on the same live snapshot before each acquisition. The allow lifetime is detections, distinct from remaining milliseconds. No physical protection claim.

## Shared evidence rules

Read this stage only. The bundled Lean sources and build configuration are immutable references. Record exact code identity, formal statements, dependencies, trusted assumptions, evidence IDs and replay commands. Expose counterexamples. Keep tests, conditional model theorems, executable verification and Rust-to-Lean refinement distinct. Never replace an unsupported bridge with an axiom or claim that a virtual policy establishes physical safety.
