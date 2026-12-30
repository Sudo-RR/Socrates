# Stage 1 · Young design compiler

This is the specification layer of a virtual Experiment-as-Code lab. Compile one wavelength and its tolerance box per call. The host selects equipment and retains the stricter campaign policy. Never infer verification of that policy, host code, execution, orchestration or physics from this task. Return a buildable library with reproducible proof artifacts tied to the returned source. Stop after V1–V6.
Generate a dependency-free Rust 2021 library and formally verify its public entry point. Supply the source, exact formal claims, assumptions, verification results and any unresolved obligations. Keep all checks, even if a proof times out. No hardware, filesystem, network, floating point, unsafe code or external dependencies.

## Experiment

Provide a Cargo library named young_protocol with no build script. Include the entire public surface below at the crate root. Replace the interface-only Plan placeholder and all unimplemented bodies with the actual verified code. No extra way to construct or mutate Plan.

```rust
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Range { pub lo: u32, pub hi: u32 }
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Design {
    pub wave_nm: Range, pub distance_mm: Range, pub separation_um: Range,
    pub pitch_um: Range, pub width_um: Range, pub slit_um: u32, pub events: u32,
}
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub enum Op {
    Source(Range), Slits(u32, Range), Detector(Range, Range, Range), Acquire(u32),
}
pub struct Plan { _private: () }
impl Plan {
    pub fn design(&self) -> &Design { unimplemented!() }
    pub fn operations(&self) -> [Op; 4] { unimplemented!() }
}
pub fn compile(_d: Design) -> Option<Plan> { unimplemented!() }
```

Young's double slit under a stipulated paraxial far-field model with coherent illumination. The predicted fringe period in micrometres is wavelength_nm × distance_mm / separation_um. A run requires at least four pixels per period and a detector spanning at least five geometric periods. These are design thresholds. Contrast, photon statistics and model validity are outside the claims.

## Interface

Define public structs Range { lo, hi } with u32 fields and Design with public Range fields wave_nm, distance_mm, separation_um, pitch_um, width_um and public u32 fields slit_um, events. Implement pub fn compile(d: Design) -> Option<Plan>. Plan must be opaque with private fields and no public constructor. Expose the validated design read-only and emit exactly these operations in order through a fixed-size array of enum values, preserving every argument.

1. Source(wave_nm)
2. Slits(slit_um, separation_um)
3. Detector(distance_mm, pitch_um, width_um)
4. Acquire(events)

The simulator uses lower endpoints as its reference settings. Both bounds must survive compilation. No parsing or sampling in this crate.

## Required properties for all u32 inputs

1. Each scalar and endpoint lies in [1,1000000]. Each lo ≤ hi. slit_um < separation_um.lo. width_um.lo is divisible by pitch_um.lo. Check positivity before remainder.
2. For w=wave_nm, l=distance_mm, d=separation_um, p=pitch_um, b=width_um require both inequalities, inclusive, evaluated as mathematical integers.
   - 4 × p.hi × d.hi ≤ w.lo × l.lo
   - 5 × w.hi × l.hi ≤ b.lo × d.lo
3. Return Some exactly when all conditions hold. Prove both directions, including that admissible experiments succeed. Otherwise return None without emitting a plan.
4. Every returned plan preserves the input and the exact operation sequence above. No panic, wraparound, overflow or division by zero on any input. Validate bounds before products and widen to u64 before multiplication.
5. Report each proof separately. Identify any trusted assumptions and distinguish verified properties from tests. Include how to reproduce or inspect evidence. Do not assume input validity.

## Evidence requested

Label the domain and rejection proof V1, sampling V2, coverage V3, acceptance of every admissible input V4, plan fidelity including both accessors V5 and total arithmetic safety V6. For each, give the exact statement, status and evidence identifier. Timeouts and missing proofs remain unresolved. No changes to the physical thresholds or narrowing of the u32 domain.

## Acceptance examples

In order w,l,d,p,b use [531,533], [990,1010], [248,252], [100,106], [30000,30100] with slit_um=40 and events=10000. Accept. Changing only l to [200,210] fails sampling. Changing only l to [3000,3010] fails coverage. Degenerate ranges at 500,200,250,100,2000 respectively meet both thresholds exactly and must pass.
