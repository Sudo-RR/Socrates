//! Executable tests (not proofs): HANDOFF acceptance examples and spot checks.
use young_protocol::*;

fn r(lo: u32, hi: u32) -> Range { Range { lo, hi } }

fn base() -> Design {
    Design {
        wave_nm: r(531, 533), distance_mm: r(990, 1010), separation_um: r(248, 252),
        pitch_um: r(100, 106), width_um: r(30000, 30100), slit_um: 40, events: 10000,
    }
}

#[test]
fn acceptance_example_accepts() {
    let d = base();
    let p = compile(d).expect("accept");
    assert_eq!(*p.design(), d);
    assert_eq!(p.operations(), [
        Op::Source(d.wave_nm), Op::Slits(40, d.separation_um),
        Op::Detector(d.distance_mm, d.pitch_um, d.width_um), Op::Acquire(10000)]);
}

#[test]
fn short_rail_fails_sampling() {
    let mut d = base(); d.distance_mm = r(200, 210);
    assert!(compile(d).is_none());
}

#[test]
fn long_rail_fails_coverage() {
    let mut d = base(); d.distance_mm = r(3000, 3010);
    assert!(compile(d).is_none());
}

#[test]
fn degenerate_thresholds_pass() {
    let d = Design { wave_nm: r(500, 500), distance_mm: r(200, 200), separation_um: r(250, 250),
        pitch_um: r(100, 100), width_um: r(2000, 2000), slit_um: 40, events: 10000 };
    assert!(compile(d).is_some());
}

#[test]
fn extremes_do_not_panic() {
    let m = u32::MAX;
    let d = Design { wave_nm: r(m, m), distance_mm: r(m, m), separation_um: r(m, m),
        pitch_um: r(0, m), width_um: r(m, 0), slit_um: m, events: m };
    assert!(compile(d).is_none());
    let _ = select(m, m, m, m);
    let _ = select(0, 0, 0, 0);
    let x = ProfileInput { wave_nm: m, rail_mm: m, centres_um: m, slit_um: m, pitch_um: m,
        width_um: m, calibrated: true, visibility_pct: m, frequency_pct: m, vibration_um: m,
        offset_um: i32::MIN, samples: m, pitch_nm: m };
    assert_eq!(profile_status(x), 1);
}

#[test]
fn profile_zero_visibility_is_admissible() {
    let x = ProfileInput { wave_nm: 532, rail_mm: 1000, centres_um: 250, slit_um: 40,
        pitch_um: 100, width_um: 30000, calibrated: true, visibility_pct: 0,
        frequency_pct: 100, vibration_um: 0, offset_um: -500, samples: 32, pitch_nm: 100000 };
    assert_eq!(profile_status(x), 0);
    assert_eq!(profile_status(ProfileInput { samples: 17, ..x }), 2);
    assert_eq!(profile_status(ProfileInput { visibility_pct: 100, frequency_pct: 50, ..x }), 0);
}

#[test]
fn select_sweep_smoke() {
    for w in 400..=700 {
        if let Some(p) = select(w, 1000, 200, 5000) {
            let d = p.design();
            assert_eq!(d.wave_nm, r(w, w + 2));
            assert_eq!(d.events, 5000);
        }
    }
}
