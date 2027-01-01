# Stage 1 · Young design compiler

This is the specification layer of a virtual Experiment-as-Code lab. Compile one wavelength and its tolerance box per call. The host selects equipment and retains the stricter campaign policy. Never infer verification of that policy, host code, execution, orchestration or physics from this task. Return a buildable library with reproducible proof artifacts tied to the returned source. Include V7 through V10 below.
Generate a dependency-free Rust 2021 library and formally verify its public entry points. Supply the source, exact formal claims, assumptions, verification results and any unresolved obligations. Keep all checks, even if a proof times out. No hardware, filesystem, network, floating point, unsafe code or external dependencies.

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
pub fn select(wave_nm:u32, target_um:u32, tolerance_um:u32, events:u32) -> Option<Plan> { unimplemented!() }
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct ProfileInput {
    pub wave_nm: u32, pub rail_mm: u32, pub centres_um: u32, pub slit_um: u32,
    pub pitch_um: u32, pub width_um: u32, pub calibrated: bool,
    pub visibility_pct: u32, pub frequency_pct: u32, pub vibration_um: u32,
    pub offset_um: i32, pub samples: u32, pub pitch_nm: u32,
}
pub fn profile_status(input: ProfileInput) -> u8 { unimplemented!() }
pub fn compile(_d: Design) -> Option<Plan> { unimplemented!() }
```

Young's double slit under a stipulated paraxial far-field model with coherent illumination. The predicted fringe period in micrometres is wavelength_nm × distance_mm / separation_um. A run requires at least four pixels per period and a detector spanning at least five geometric periods. These are design thresholds. Contrast, photon statistics and model validity are outside the claims.

## Interface

Define public structs Range { lo, hi } with u32 fields and Design with public Range fields wave_nm, distance_mm, separation_um, pitch_um, width_um and public u32 fields slit_um, events. Implement #[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct ProfileInput {
    pub wave_nm: u32, pub rail_mm: u32, pub centres_um: u32, pub slit_um: u32,
    pub pitch_um: u32, pub width_um: u32, pub calibrated: bool,
    pub visibility_pct: u32, pub frequency_pct: u32, pub vibration_um: u32,
    pub offset_um: i32, pub samples: u32, pub pitch_nm: u32,
}
pub fn profile_status(input: ProfileInput) -> u8 { unimplemented!() }
pub fn compile(d: Design) -> Option<Plan>. Plan must be opaque with private fields and no public constructor. Expose the validated design read-only and emit exactly these operations in order through a fixed-size array of enum values, preserving every argument.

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

## V7 and V8 · Scientific intent

Implement select for a single wavelength of an ordered sweep. Accept w in 400..=700, target in 1..=30000, tolerance in 0..=30000 and events in 1..=100000. Otherwise return None. Enumerate the Cartesian product L in [200,750,990,3000] mm, d in [248,400] µm and p in [200,100,50] µm in that nesting and order. Fix a=40 µm, b=[30000,30100] µm. Intervals are [w,w+2], [L,L+20], [d,d+4], [p,p+6]. Require compile success, Young.Mechanical and both precision tests below.

- 8(p+6)(d+4) ≤ wL and 8(w+2)(L+20) ≤ 30000d.
- max(0,target−tolerance)(d+4) ≤ wL and (w+2)(L+20) ≤ (target+tolerance)d.

V7. Return the first qualifying plan with exact inputs and operations or None iff no candidate qualifies or inputs are invalid. Preserve arithmetic safety on every u32 input.
V8. Map the integer products to Young.sampling, Young.coverage and Young.robust_design in theory/. Provide a checked refinement argument connecting accepted Rust values to those hypotheses, documenting the numeric representation. If unavailable mark this bridge unresolved. Carrier periodicity alone cannot guarantee visibility. Do not change the original compile domain.

## Independent profile comparison (V9 and V10)

V1–V8 remain unchanged for spacing. Use Protocol.compile and Protocol.compiled_period in namespace Young as additional immutable references for V8. The profile study asks which detector profile fits the same apparatus. Its decision never emits a Plan or grants acquisition permission.

V9. Prove exact classification of every typed ProfileInput. Return 1 if any of the following requirements fails, even with unsupported samples. All ranges include endpoints.

- wave_nm in 400..700, rail_mm in 100..3980, centres_um in 100..796, slit_um in 5..90 and strictly below centres_um.
- pitch_um one of 50, 100, 200, width_um exactly 30000 and calibrated true.
- visibility_pct in 0..100, frequency_pct in 50..200, vibration_um in 0..100 and offset_um in -500..500.
- pitch_nm equals 1000 times pitch_um over mathematical integers.

Otherwise return 0 for samples in {16,32,64} and 2 for any other sample count. These mean admissible for offline comparison and unresolved respectively. Prove totality and arithmetic safety including i32::MIN and u32::MAX. Parse errors and values outside these Rust types must be handled by the host before conversion. No wrapping conversions.

V10. Prove status invariant under substitution of any two in-domain visibility and frequency pairs with all other fields fixed. In particular retain zero visibility. No fringe count, optical period or expected signal is a shared premise. Exclude numerical prediction fidelity and physical truth from these claims. Report each independently of V1–V8.

## Shared evidence rules

Read this stage only. The bundled Lean sources and build configuration are immutable references. Record exact code identity, formal statements, dependencies, trusted assumptions, evidence IDs and replay commands. Expose counterexamples. Keep tests, conditional model theorems, executable verification and Rust-to-Lean refinement distinct. Never replace an unsupported bridge with an axiom or claim that a virtual policy establishes physical safety.
