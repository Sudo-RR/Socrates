# Stage 2 · Instrument authorization

Generate a dependency-free Rust 2021 library named young_execution. Implement the following pure decision function and formally verify the exact returned source for all inputs. Replace the placeholder body.

```rust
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

Use neither external dependencies nor assumed preconditions on inputs. Report each ID, exact statement, assumptions, proof status, evidence and replay instructions. Mark missing proofs unresolved. This decides permission only. It cannot establish calibration truth, physical safety or correctness of the caller.
