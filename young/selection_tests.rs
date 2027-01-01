#[test]
fn intent() {
    use young_protocol::select;
    for (w,p) in [(450,100),(532,100),(650,200)] {
        let plan=select(w,1600,500,5000).unwrap();
        let d=plan.design();
        assert_eq!((d.wave_nm.lo,d.wave_nm.hi),(w,w+2));
        assert_eq!((d.distance_mm.lo,d.distance_mm.hi),(750,770));
        assert_eq!((d.separation_um.lo,d.separation_um.hi),(248,252));
        assert_eq!((d.pitch_um.lo,d.pitch_um.hi),(p,p+6));
        assert_eq!(d.events,5000);
    }
    for (w,t,b,n) in [(532,500,0,1),(399,1600,500,1),(532,1600,500,100001),
        (532,u32::MAX,500,1),(532,1600,u32::MAX,1)] {
        assert!(select(w,t,b,n).is_none());
    }
}

#[test]
fn profile_alternatives() {
    use young_protocol::{profile_status, ProfileInput};
    for visibility_pct in [0, 50, 100] {
        for frequency_pct in [50, 100, 200] {
            // Includes geometry unsuitable for a spacing measurement.
            let input = ProfileInput {
                wave_nm: 532, rail_mm: 200, centres_um: 400, slit_um: 40,
                pitch_um: 200, width_um: 30000, calibrated: true,
                visibility_pct, frequency_pct, vibration_um: 100,
                offset_um: -500, samples: 16, pitch_nm: 200000,
            };
            assert_eq!(profile_status(input), 0);
            assert_eq!(profile_status(ProfileInput { samples: 1, ..input }), 2);
        }
    }
}

#[test]
fn profile_faults_take_precedence() {
    use young_protocol::{profile_status, ProfileInput};
    let input = ProfileInput {
        wave_nm: 532, rail_mm: 990, centres_um: 248, slit_um: 40,
        pitch_um: 50, width_um: 30000, calibrated: true,
        visibility_pct: 0, frequency_pct: 100, vibration_um: 0,
        offset_um: 0, samples: 1, pitch_nm: 50000,
    };
    for bad in [
        ProfileInput { offset_um: i32::MIN, ..input },
        ProfileInput { pitch_um: u32::MAX, ..input },
        ProfileInput { calibrated: false, ..input },
        ProfileInput { pitch_nm: 50, ..input },
        ProfileInput { frequency_pct: 201, ..input },
        ProfileInput { visibility_pct: 101, ..input },
    ] {
        assert_eq!(profile_status(bad), 1);
    }
}
