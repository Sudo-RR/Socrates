use std::io::{self, BufRead};
use young_protocol::{profile_status, ProfileInput};

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("read profile");
        let mut fields = line.split_whitespace();
        let mut next = || fields.next().expect("missing field");
        let input = ProfileInput {
            wave_nm: next().parse().unwrap(),
            rail_mm: next().parse().unwrap(),
            centres_um: next().parse().unwrap(),
            slit_um: next().parse().unwrap(),
            pitch_um: next().parse().unwrap(),
            width_um: next().parse().unwrap(),
            calibrated: next().parse().unwrap(),
            visibility_pct: next().parse().unwrap(),
            frequency_pct: next().parse().unwrap(),
            vibration_um: next().parse().unwrap(),
            offset_um: next().parse().unwrap(),
            samples: next().parse().unwrap(),
            pitch_nm: next().parse().unwrap(),
        };
        assert!(fields.next().is_none());
        println!("{}", profile_status(input));
    }
}
