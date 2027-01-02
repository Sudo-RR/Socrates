//! `young_manifest`: one trusted checker for untrusted experiment manifests.
//!
//! The optimiser and agents are untrusted proposers. This crate decides
//! admission for one declarative manifest. For the covered operation (two
//! untagged slits) it delegates to the formally reviewed `young_protocol::compile`
//! contract. Every manifest also passes `young_execution::guard` and `allow`
//! on the host's live snapshot. The remaining checks (N-slit geometry,
//! far-field applicability, full-extent sampling, scan window, polarisation
//! modes) are an UNVERIFIED extension proposed for Aristotle Run 4/5.
//! Integer arithmetic only; every product is formed in `u64` after bounding.
#![forbid(unsafe_code)]

use young_execution::{allow, guard, Command, Live};
use young_protocol::{compile, Design, Range};

/// Specification bits.
pub const DOMAIN: u32 = 1;
pub const GEOMETRY: u32 = 2;
pub const FAR_FIELD: u32 = 4;
pub const SAMPLING: u32 = 8;
pub const WINDOW: u32 = 16;
pub const POLARISATION: u32 = 32;
pub const PROTOCOL: u32 = 64;
pub const COVERAGE: u32 = 128;

/// Detector width used by the reviewed stage 1 contract.
pub const WIDTH_UM: u32 = 30_000;
const LIMIT: u64 = 1_000_000;

/// Units: nm, mm, µm, ms. `tag_deg` polarises every odd slit (slit 0 at 0°).
/// Angles are 0, 45 or 90; a negative value means the element is absent.
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Manifest {
    pub slits: u32,
    pub slit_um: u32,
    pub separation_um: u32,
    pub wavelength_nm: u32,
    pub distance_mm: u32,
    pub pitch_um: u32,
    pub tag_deg: i32,
    pub analyser_deg: i32,
    pub exposure_ms: u32,
    pub power: u32,
    pub divisor: u32,
    pub positions: u32,
    pub max_abs_um: u32,
}

/// Host snapshot and orchestration budget, supplied immediately before execution.
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Snapshot {
    pub live: Live,
    pub valid_for: u32,
    pub spent: u32,
    pub budget: u32,
}

#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Verdict {
    pub specification: u32,
    /// 0 rejected by the reviewed compiler, 1 accepted, 2 not covered by it.
    pub protocol: u8,
    pub execution: u32,
    pub batch: bool,
}

impl Verdict {
    pub fn admitted(&self) -> bool {
        self.specification == 0 && self.execution == 0 && self.batch
    }
}

fn angle_ok(x: i32) -> bool {
    x < 0 || x == 0 || x == 45 || x == 90
}

pub fn specification(m: &Manifest) -> (u32, u8) {
    let scalars = [m.slit_um, m.separation_um, m.wavelength_nm, m.distance_mm, m.pitch_um,
                   m.exposure_ms, m.positions];
    if scalars.iter().any(|&v| v == 0 || v as u64 > LIMIT) || m.max_abs_um as u64 > LIMIT
        || m.positions > 512 || !(1..=3).contains(&m.slits) {
        return (DOMAIN, 2);
    }
    let mut mask = 0;
    let (n, a, d) = (m.slits as u64, m.slit_um as u64, m.separation_um as u64);
    let (w, l, p) = (m.wavelength_nm as u64, m.distance_mm as u64, m.pitch_um as u64);
    if n >= 2 && a >= d {
        mask |= GEOMETRY;
    }
    // Full illuminated extent D = (N-1)d + a, in µm; λL in nm·mm = µm².
    let extent = (n - 1) * d + a;
    let scale = w * l;
    if 10 * extent * extent > scale {
        mask |= FAR_FIELD;
    }
    if 4 * p * extent >= scale {
        mask |= SAMPLING;
    }
    // |x| + p/2 ≤ 0.05 L, with L in mm and x in µm.
    if 2 * (m.max_abs_um as u64) + p > 100 * l {
        mask |= WINDOW;
    }
    if !angle_ok(m.tag_deg) || !angle_ok(m.analyser_deg) || (m.tag_deg >= 0 && n < 2) {
        mask |= POLARISATION;
    }
    if WIDTH_UM as u64 % p != 0 || (n >= 2 && 5 * scale > WIDTH_UM as u64 * d) {
        mask |= COVERAGE;
    }
    let covered = n == 2 && m.tag_deg < 0 && m.analyser_deg < 0;
    let protocol = if !covered {
        2
    } else {
        let one = |x| Range { lo: x, hi: x };
        let plan = compile(Design {
            wave_nm: one(m.wavelength_nm),
            distance_mm: one(m.distance_mm),
            separation_um: one(m.separation_um),
            pitch_um: one(m.pitch_um),
            width_um: one(WIDTH_UM),
            slit_um: m.slit_um,
            events: m.positions,
        });
        if plan.is_none() {
            mask |= PROTOCOL;
        }
        plan.is_some() as u8
    };
    (mask, protocol)
}

pub fn check(m: &Manifest, s: &Snapshot) -> Verdict {
    let (spec, protocol) = specification(m);
    let cmd = Command { w: m.wavelength_nm, l: m.distance_mm, d: m.separation_um, a: m.slit_um,
                        power: m.power, divisor: m.divisor, ms: m.exposure_ms };
    let execution = guard(cmd, s.live);
    let batch = allow(s.live.online, s.live.mounted, s.live.tuned, s.live.dark,
                      s.valid_for, s.spent, s.budget, m.positions);
    Verdict { specification: spec, protocol, execution, batch }
}

/// Parses one whitespace-separated line of 25 integers. `None` on any error.
pub fn parse(line: &str) -> Option<(Manifest, Snapshot)> {
    let v: Vec<i64> = line.split_whitespace().map(|t| t.parse().ok()).collect::<Option<_>>()?;
    if v.len() != 25 {
        return None;
    }
    let u = |i: usize| u32::try_from(v[i]).ok();
    let i = |k: usize| i32::try_from(v[k]).ok();
    let b = |k: usize| match v[k] { 0 => Some(false), 1 => Some(true), _ => None };
    let m = Manifest {
        slits: u(0)?, slit_um: u(1)?, separation_um: u(2)?, wavelength_nm: u(3)?,
        distance_mm: u(4)?, pitch_um: u(5)?, tag_deg: i(6)?, analyser_deg: i(7)?,
        exposure_ms: u(8)?, power: u(9)?, divisor: u(10)?, positions: u(11)?,
        max_abs_um: u(12)?,
    };
    let live = Live {
        online: b(13)?, mounted: b(14)?, tuned: b(15)?, interlock: b(16)?, settled: b(17)?,
        dark: u(18)?, remaining: u(19)?, filter: u(20)?, wavelength: u(21)?,
    };
    Some((m, Snapshot { live, valid_for: u(22)?, spent: u(23)?, budget: u(24)? }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn base() -> (Manifest, Snapshot) {
        let m = Manifest { slits: 2, slit_um: 40, separation_um: 150, wavelength_nm: 532,
                           distance_mm: 990, pitch_um: 50, tag_deg: -1, analyser_deg: -1,
                           exposure_ms: 10, power: 100, divisor: 1, positions: 16,
                           max_abs_um: 20_000 };
        let live = Live { online: true, mounted: true, tuned: true, interlock: true,
                          settled: true, dark: 1, remaining: 500, filter: 1, wavelength: 532 };
        (m, Snapshot { live, valid_for: 100_000, spent: 0, budget: 4096 })
    }

    #[test]
    fn covered_design_uses_reviewed_compiler() {
        let (m, s) = base();
        let v = check(&m, &s);
        assert!(v.admitted(), "{v:?}");
        assert_eq!(v.protocol, 1);
    }

    #[test]
    fn rejects_inadmissible_specifications() {
        let (m, s) = base();
        let cases = [
            (Manifest { slit_um: 150, ..m }, GEOMETRY),
            (Manifest { distance_mm: 100, ..m }, FAR_FIELD),
            (Manifest { slits: 1, pitch_um: 400, distance_mm: 100, ..m }, SAMPLING),
            (Manifest { max_abs_um: 60_000, ..m }, WINDOW),
            (Manifest { tag_deg: 30, ..m }, POLARISATION),
            (Manifest { slits: 1, tag_deg: 90, ..m }, POLARISATION),
            (Manifest { slits: 4, ..m }, DOMAIN),
            (Manifest { exposure_ms: 0, ..m }, DOMAIN),
        ];
        for (bad, bit) in cases {
            let v = check(&bad, &s);
            assert!(!v.admitted());
            assert_ne!(v.specification & bit, 0, "{bad:?} {v:?}");
        }
    }

    #[test]
    fn extension_is_not_reported_as_covered() {
        let (m, s) = base();
        for ext in [Manifest { slits: 3, slit_um: 20, separation_um: 100, ..m },
                    Manifest { tag_deg: 90, analyser_deg: 45, ..m }] {
            let v = check(&ext, &s);
            assert_eq!(v.protocol, 2);
            assert!(v.admitted(), "{v:?}");
        }
    }

    #[test]
    fn execution_guard_blocks_dose_and_state() {
        let (m, s) = base();
        assert_ne!(check(&Manifest { power: 400, exposure_ms: 25, ..m }, &s).execution, 0);
        let live = Live { interlock: false, ..s.live };
        assert!(!check(&m, &Snapshot { live, ..s }).admitted());
        assert!(!check(&m, &Snapshot { spent: 4090, ..s }).admitted());
    }

    #[test]
    fn parse_is_strict() {
        assert!(parse("1 2 3").is_none());
        assert!(parse(&"1 ".repeat(25)).is_some());
        assert!(parse(&format!("{} x", "1 ".repeat(24))).is_none());
        assert!(parse(&format!("{}2 {}", "1 ".repeat(13), "1 ".repeat(11))).is_none());
        assert!(parse(&format!("-1 {}", "1 ".repeat(24))).is_none());
    }
}
