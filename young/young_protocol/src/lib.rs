//! Stage 1 · Young design compiler (HANDOFF.md, V1–V10).
//!
//! Dependency-free, no floating point, no unsafe code, no I/O.
//! Every product is evaluated in `u64` after the operands have been
//! bounded, so no arithmetic can overflow, wrap or divide by zero.
#![forbid(unsafe_code)]

/// Closed interval `[lo, hi]` of a design quantity.
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Range {
    pub lo: u32,
    pub hi: u32,
}

/// Tolerance box for one Young double-slit experiment.
/// Units: wavelength nm, distance mm, all other lengths µm.
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Design {
    pub wave_nm: Range,
    pub distance_mm: Range,
    pub separation_um: Range,
    pub pitch_um: Range,
    pub width_um: Range,
    pub slit_um: u32,
    pub events: u32,
}

/// Simulator operations, emitted in this order by [`Plan::operations`].
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub enum Op {
    Source(Range),
    Slits(u32, Range),
    Detector(Range, Range, Range),
    Acquire(u32),
}

/// A validated design. Only [`compile`] (and [`select`], through
/// `compile`) can construct it; it has no public fields, no public
/// constructor and no mutating methods.
pub struct Plan {
    design: Design,
}

impl Plan {
    /// The validated design, read-only.
    pub fn design(&self) -> &Design {
        &self.design
    }

    /// The four simulator operations, preserving every argument.
    pub fn operations(&self) -> [Op; 4] {
        let d = &self.design;
        [
            Op::Source(d.wave_nm),
            Op::Slits(d.slit_um, d.separation_um),
            Op::Detector(d.distance_mm, d.pitch_um, d.width_um),
            Op::Acquire(d.events),
        ]
    }
}

const LIMIT: u32 = 1_000_000;

fn scalar_ok(x: u32) -> bool {
    1 <= x && x <= LIMIT
}

fn range_ok(r: Range) -> bool {
    1 <= r.lo && r.lo <= r.hi && r.hi <= LIMIT
}

/// Requirement 1. Positivity of `pitch_um.lo` is established by
/// `range_ok` before the remainder is evaluated (short-circuit `&&`).
fn domain_ok(d: &Design) -> bool {
    range_ok(d.wave_nm)
        && range_ok(d.distance_mm)
        && range_ok(d.separation_um)
        && range_ok(d.pitch_um)
        && range_ok(d.width_um)
        && scalar_ok(d.slit_um)
        && scalar_ok(d.events)
        && d.slit_um < d.separation_um.lo
        && d.width_um.lo % d.pitch_um.lo == 0
}

/// Requirement 2, sampling: 4 · p.hi · d.hi ≤ w.lo · l.lo.
/// Only called once `domain_ok` holds, so every factor is ≤ 10^6
/// and every product is < 2^64.
fn sampling_ok(d: &Design) -> bool {
    4u64 * (d.pitch_um.hi as u64) * (d.separation_um.hi as u64)
        <= (d.wave_nm.lo as u64) * (d.distance_mm.lo as u64)
}

/// Requirement 2, coverage: 5 · w.hi · l.hi ≤ b.lo · d.lo.
fn coverage_ok(d: &Design) -> bool {
    5u64 * (d.wave_nm.hi as u64) * (d.distance_mm.hi as u64)
        <= (d.width_um.lo as u64) * (d.separation_um.lo as u64)
}

/// Returns `Some` exactly when the design meets requirements 1 and 2.
pub fn compile(d: Design) -> Option<Plan> {
    if domain_ok(&d) && sampling_ok(&d) && coverage_ok(&d) {
        Some(Plan { design: d })
    } else {
        None
    }
}

// ---------------------------------------------------------------------
// V7 · select
// ---------------------------------------------------------------------

const SLIT_UM: u32 = 40;
const WIDTH_UM: Range = Range { lo: 30_000, hi: 30_100 };

/// Virtual rail endpoints including travel tolerance (the theory's
/// `Young.Mechanical l d a`), evaluated over `u64`.
fn mechanical(l: u32, d: u32, a: u32) -> bool {
    let l = l as u64;
    let d = d as u64;
    let a = a as u64;
    100 <= l && l + 20 <= 4000 && 5 <= a && a <= 90 && a < d && 100 <= d && d + 4 <= 800
}

/// Tries one grid point. Caller guarantees `w <= 700`, `l <= 3000`,
/// `d <= 400`, `p <= 200`, `t_lo <= 30000`, `t_hi <= 60000`.
fn candidate(w: u32, t_lo: u32, t_hi: u32, events: u32, l: u32, d: u32, p: u32) -> Option<Plan> {
    let w64 = w as u64;
    let l64 = l as u64;
    let d64 = d as u64;
    let p64 = p as u64;
    let wl = w64 * l64;
    // 8(p+6)(d+4) ≤ wL  and  8(w+2)(L+20) ≤ 30000 d
    let precise = 8 * (p64 + 6) * (d64 + 4) <= wl && 8 * (w64 + 2) * (l64 + 20) <= 30_000 * d64;
    // max(0, target − tolerance)(d+4) ≤ wL  and  (w+2)(L+20) ≤ (target+tolerance) d
    let on_target = (t_lo as u64) * (d64 + 4) <= wl && (w64 + 2) * (l64 + 20) <= (t_hi as u64) * d64;
    if mechanical(l, d, SLIT_UM) && precise && on_target {
        compile(Design {
            wave_nm: Range { lo: w, hi: w + 2 },
            distance_mm: Range { lo: l, hi: l + 20 },
            separation_um: Range { lo: d, hi: d + 4 },
            pitch_um: Range { lo: p, hi: p + 6 },
            width_um: WIDTH_UM,
            slit_um: SLIT_UM,
            events,
        })
    } else {
        None
    }
}

/// Pitch loop, p in [200, 100, 50].
fn try_separation(w: u32, t_lo: u32, t_hi: u32, events: u32, l: u32, d: u32) -> Option<Plan> {
    if let Some(plan) = candidate(w, t_lo, t_hi, events, l, d, 200) {
        return Some(plan);
    }
    if let Some(plan) = candidate(w, t_lo, t_hi, events, l, d, 100) {
        return Some(plan);
    }
    candidate(w, t_lo, t_hi, events, l, d, 50)
}

/// Separation loop, d in [248, 400].
fn try_rail(w: u32, t_lo: u32, t_hi: u32, events: u32, l: u32) -> Option<Plan> {
    if let Some(plan) = try_separation(w, t_lo, t_hi, events, l, 248) {
        return Some(plan);
    }
    try_separation(w, t_lo, t_hi, events, l, 400)
}

/// Compiles the first qualifying grid point for one wavelength of a sweep,
/// enumerating L in [200, 750, 990, 3000] mm, then d in [248, 400] µm,
/// then p in [200, 100, 50] µm.
pub fn select(wave_nm: u32, target_um: u32, tolerance_um: u32, events: u32) -> Option<Plan> {
    if !(400 <= wave_nm
        && wave_nm <= 700
        && 1 <= target_um
        && target_um <= 30_000
        && tolerance_um <= 30_000
        && 1 <= events
        && events <= 100_000)
    {
        return None;
    }
    // max(0, target − tolerance) and target + tolerance, both exact here.
    let t_lo = if target_um >= tolerance_um { target_um - tolerance_um } else { 0 };
    let t_hi = target_um + tolerance_um;
    if let Some(plan) = try_rail(wave_nm, t_lo, t_hi, events, 200) {
        return Some(plan);
    }
    if let Some(plan) = try_rail(wave_nm, t_lo, t_hi, events, 750) {
        return Some(plan);
    }
    if let Some(plan) = try_rail(wave_nm, t_lo, t_hi, events, 990) {
        return Some(plan);
    }
    try_rail(wave_nm, t_lo, t_hi, events, 3000)
}

// ---------------------------------------------------------------------
// V9 / V10 · profile comparison
// ---------------------------------------------------------------------

/// One detector-profile record, already converted to Rust types by the host.
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct ProfileInput {
    pub wave_nm: u32,
    pub rail_mm: u32,
    pub centres_um: u32,
    pub slit_um: u32,
    pub pitch_um: u32,
    pub width_um: u32,
    pub calibrated: bool,
    pub visibility_pct: u32,
    pub frequency_pct: u32,
    pub vibration_um: u32,
    pub offset_um: i32,
    pub samples: u32,
    pub pitch_nm: u32,
}

/// 1 = a requirement fails; 0 = admissible for offline comparison
/// (samples in {16, 32, 64}); 2 = unresolved (any other sample count).
/// Never emits a Plan or grants acquisition permission. Visibility and
/// frequency only enter through their domain checks.
pub fn profile_status(input: ProfileInput) -> u8 {
    let x = input;
    let ok = 400 <= x.wave_nm
        && x.wave_nm <= 700
        && 100 <= x.rail_mm
        && x.rail_mm <= 3980
        && 100 <= x.centres_um
        && x.centres_um <= 796
        && 5 <= x.slit_um
        && x.slit_um <= 90
        && x.slit_um < x.centres_um
        && (x.pitch_um == 50 || x.pitch_um == 100 || x.pitch_um == 200)
        && x.width_um == 30_000
        && x.calibrated
        && x.visibility_pct <= 100
        && 50 <= x.frequency_pct
        && x.frequency_pct <= 200
        && x.vibration_um <= 100
        && -500 <= x.offset_um
        && x.offset_um <= 500
        && (x.pitch_nm as u64) == 1000u64 * (x.pitch_um as u64);
    if !ok {
        1
    } else if x.samples == 16 || x.samples == 32 || x.samples == 64 {
        0
    } else {
        2
    }
}
