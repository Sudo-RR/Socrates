# Stage 3 · Dispatch and recovery policy

Generate a dependency-free Rust 2021 library named young_dispatch. Implement and formally verify both pure functions below. Replace the placeholders.

```rust
pub fn dispatch(required: u32, done: u32, requested: u32, busy_elsewhere: u32,
                online: u32) -> bool { unimplemented!() }
pub fn replacement(budget: u32, spent: u32, batch: u32, wavelengths: u32,
                   already_replaced: bool) -> Option<u32> { unimplemented!() }
```

The first two masks encode predecessor and completed steps. The other three encode requested devices, devices leased by others and online devices. Each namespace has 32 bits. This is one atomic eligibility decision under a host-owned scheduler lock.

- O1. Dispatch implies every required step is done and at least one device is requested.
- O2. Dispatch implies every requested device is online and none are busy elsewhere. Conversely dispatch must succeed whenever all O1 and O2 conditions hold.
- O3. Replacement is permitted exactly once under a truthful history flag. Return Some(budget − spent) iff already_replaced is false, budget is in 1..=100000, spent ≤ budget, batch is in 100..=1000, wavelengths in 2..=8 and the remaining budget covers batch × wavelengths. Otherwise return None.
- O4. For all u32 inputs evaluate without panic, overflow, wraparound, unsafe code or side effects. Do not assume valid inputs.

Report exact formal statements, evidence IDs, assumptions, unresolved obligations and replay instructions against the returned source. The host provides truthful snapshots and updates leases and counters. This scope excludes whole-scheduler liveness, crash recovery and concurrency proofs.
