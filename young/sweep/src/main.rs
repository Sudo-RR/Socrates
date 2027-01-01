#![forbid(unsafe_code)]
use std::io::{self, BufRead};
use young_dispatch::{advance, dispatch, State};
use young_execution::{allow, guard, Command, Live};
use young_protocol::{compile, Design, Range};

// Private, single-threaded bench. Emit one line per decision to the sampler.
fn main() {
    let mut args = std::env::args().skip(1);
    let budget: u32 = args.next().unwrap().parse().unwrap();
    let fault = args.next().unwrap();
    let mut jobs = Vec::new();
    for (id, line) in io::stdin().lock().lines().enumerate() {
        let line = line.unwrap();
        let mut values = line.split_whitespace().map(|v| v.parse::<u32>().unwrap());
        let mut range = || Range {
            lo: values.next().unwrap(),
            hi: values.next().unwrap(),
        };
        let design = Design {
            wave_nm: range(),
            distance_mm: range(),
            separation_um: range(),
            pitch_um: range(),
            width_um: range(),
            slit_um: values.next().unwrap(),
            events: values.next().unwrap(),
        };
        assert!(values.next().is_none());
        match compile(design) {
            Some(plan) => jobs.push((id, plan)),
            None => {
                println!("reject {id}");
                return;
            }
        }
    }
    assert!((1..=8).contains(&jobs.len()));
    jobs.sort_by_key(|(_, plan)| plan.design().wave_nm.lo);
    let count = jobs.len() as u32;
    let mut done = 0;
    let mut s = State {
        index: 0,
        phase: 0,
        spent: 0,
    };
    for _ in 0..4 * count {
        let i = s.index as usize;
        let (id, plan) = &jobs[i];
        let d = plan.design();
        let w = d.wave_nm.lo;
        let same = jobs
            .get(i + 1)
            .is_some_and(|(_, next)| next.design().wave_nm.lo == w);
        // Four private device bits. Predecessors are the completed job prefix.
        let prefix = (1u32 << i) - 1;
        let busy = if fault == format!("busy:{id}") { 1 } else { 0 };
        let eligible = dispatch(prefix, done, 15, busy, 15);
        let mut authorized = false;
        if s.phase == 3 {
            let cmd = Command {
                w,
                l: d.distance_mm.lo,
                d: d.separation_um.lo,
                a: d.slit_um,
                power: 100,
                divisor: 100,
                ms: 10,
            };
            let live = Live {
                online: true,
                mounted: true,
                tuned: true,
                interlock: fault != format!("interlock:{id}"),
                settled: true,
                dark: 1,
                remaining: 500 - 10 * s.index,
                filter: 100,
                wavelength: w,
            };
            let mask = guard(cmd, live);
            let permitted = allow(
                live.online,
                live.mounted,
                live.tuned,
                live.dark,
                100000,
                s.spent,
                budget,
                d.events,
            );
            authorized = mask == 0 && permitted;
            println!("gate {id} {mask} {}", permitted as u8);
        }
        let Some(next) = advance(s, count, budget, d.events, eligible, authorized, same) else {
            println!("stop {id} {} {}", s.phase, s.spent);
            return;
        };
        println!("step {id} {} {} {}", s.phase, next.phase, next.spent);
        if s.phase == 3 {
            done |= 1 << i;
        }
        s = next;
        if s.phase == 4 {
            return;
        }
    }
    panic!("transition bound exceeded");
}
