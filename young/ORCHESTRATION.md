# Stage 3 · Dispatch and recovery policy

Generate a dependency-free Rust 2021 library named young_dispatch. Implement and formally verify all pure functions below. Replace the placeholders.

```rust
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct State { pub index:u32, pub phase:u32, pub spent:u32 }
pub fn advance(s:State, count:u32, budget:u32, cost:u32, eligible:bool, authorized:bool, same_wave:bool) -> Option<State> { unimplemented!() }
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

## O5 and O6 · Single sweep transition

A stable host sort groups requests by increasing wavelength and preserves input order within ties. The host supplies true eligibility from dispatch, authorization from both execution checks and whether the next request shares this wavelength. State phases 0 tune, 1 settle, 2 position, 3 expose, 4 finished. Reject with None unless eligible, count in 1..=8, index < count, phase ≤ 3, budget in 1..=100000 and spent ≤ budget.

O5. Phases 0..2 increment only phase. Phase 3 requires authorized and cost in 1..=budget−spent. Increment index, charge cost exactly once and set phase to 4 at count, otherwise 2 for same_wave and 0 for a change. Return None on failure. Terminal states never transition.
O6. Prove arithmetic safety and induction from (0,0,0) over successful transitions for fixed count and budget. Bound spending and prove exactly one authorized charge per completed index. State host assumptions explicitly. No claim of atomic hardware control. Include all six claims. Return a separate evidence record for each obligation.

## Shared evidence rules

Read this stage only. The bundled Lean sources and build configuration are immutable references. Record exact code identity, formal statements, dependencies, trusted assumptions, evidence IDs and replay commands. Expose counterexamples. Keep tests, conditional model theorems, executable verification and Rust-to-Lean refinement distinct. Never replace an unsupported bridge with an axiom or claim that a virtual policy establishes physical safety.
