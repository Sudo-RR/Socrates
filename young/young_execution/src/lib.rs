//! `young_execution`: Stage 2 instrument authorization (virtual policy only).
//!
//! Pure decision functions over synthetic units. All limits are fictional.
//! The host must require both `allow` and `guard` on the same live snapshot
//! before each simulated acquisition. These functions decide permission only;
//! they do not establish calibration truth, physical safety, or correctness
//! of the caller.
#![forbid(unsafe_code)]

#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Command { pub w:u32, pub l:u32, pub d:u32, pub a:u32, pub power:u32, pub divisor:u32, pub ms:u32 }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Live { pub online:bool, pub mounted:bool, pub tuned:bool, pub interlock:bool, pub settled:bool, pub dark:u32, pub remaining:u32, pub filter:u32, pub wavelength:u32 }

/// `guard` result: authorized.
pub const AUTHORIZED: u32 = 0;
/// `guard` result (alone): command outside w 400..=700, power 1..=1000,
/// divisor in {1, 100}, ms 1..=500.
pub const DOMAIN: u32 = 1;
/// Rail geometry fails `Young.Mechanical l d a` (l in mm, d and a in µm).
pub const MECHANICAL: u32 = 2;
/// Some `Live` Boolean is false.
pub const LIVE_FLAG: u32 = 4;
/// `filter != divisor` or `wavelength != w`.
pub const MISMATCH: u32 = 8;
/// `dark > 2` or `remaining` outside `[ms, 500]`.
pub const CALIBRATION: u32 = 16;
/// `4u >= 2000k`.
pub const PEAK: u32 = 32;
/// `4ut >= 50000k`.
pub const DOSE: u32 = 64;
/// `8ut >= 30000k`.
pub const CHARGE: u32 = 128;

/// Virtual rail endpoints with travel tolerance, in exact arithmetic:
/// 100 <= l, l + 20 <= 4000, 5 <= a <= 90, a < d, 100 <= d, d + 4 <= 800.
fn mechanical(l: u32, d: u32, a: u32) -> bool {
    let l = l as u64;
    let d = d as u64;
    let a = a as u64;
    100 <= l && l + 20 <= 4000 && 5 <= a && a <= 90 && a < d && 100 <= d && d + 4 <= 800
}

/// Returns 0 only on authorization. Returns exactly 1 for a command domain
/// failure; otherwise the OR of every applicable violation bit.
pub fn guard(cmd:Command, state:Live) -> u32 {
    let in_domain = 400 <= cmd.w && cmd.w <= 700
        && 1 <= cmd.power && cmd.power <= 1000
        && (cmd.divisor == 1 || cmd.divisor == 100)
        && 1 <= cmd.ms && cmd.ms <= 500;
    if !in_domain {
        return DOMAIN;
    }
    // In-domain values, widened so every product below is exact.
    let u = cmd.power as u64;
    let k = cmd.divisor as u64;
    let t = cmd.ms as u64;
    let mut mask: u32 = AUTHORIZED;
    if !mechanical(cmd.l, cmd.d, cmd.a) {
        mask |= MECHANICAL;
    }
    if !(state.online && state.mounted && state.tuned && state.interlock && state.settled) {
        mask |= LIVE_FLAG;
    }
    if state.filter != cmd.divisor || state.wavelength != cmd.w {
        mask |= MISMATCH;
    }
    if state.dark > 2 || state.remaining < cmd.ms || state.remaining > 500 {
        mask |= CALIBRATION;
    }
    if 4 * u >= 2000 * k {
        mask |= PEAK;
    }
    if 4 * u * t >= 50000 * k {
        mask |= DOSE;
    }
    if 8 * u * t >= 30000 * k {
        mask |= CHARGE;
    }
    mask
}

/// Authorizes one simulated detector batch. True exactly when online,
/// mounted and tuned hold, dark <= 2, valid_for and budget are in
/// 1..=100000, batch > 0, and the mathematical sum spent + batch is at most
/// both valid_for and budget.
pub fn allow(online: bool, mounted: bool, tuned: bool, dark: u32,
             valid_for: u32, spent: u32, budget: u32, batch: u32) -> bool {
    if !(online && mounted && tuned) {
        return false;
    }
    if dark > 2 {
        return false;
    }
    if valid_for < 1 || valid_for > 100_000 {
        return false;
    }
    if budget < 1 || budget > 100_000 {
        return false;
    }
    if batch == 0 {
        return false;
    }
    // Exact: both operands are below 2^32, so the u64 sum cannot overflow.
    let total = spent as u64 + batch as u64;
    total <= valid_for as u64 && total <= budget as u64
}
