//! Tests for young_dispatch (ORCHESTRATION.md O1-O6).
//! These are executable tests only; they are not formal proofs.
use young_dispatch::{advance, dispatch, replacement, State};

const EDGE: [u32; 12] = [0, 1, 2, 3, 7, 8, 9, 99, 100, 100_000, 100_001, u32::MAX];

fn bit_model(required: u32, done: u32, requested: u32, busy: u32, online: u32) -> bool {
    let mut ok_steps = true;
    let mut any = false;
    let mut ok_online = true;
    let mut ok_idle = true;
    for i in 0..32 {
        let b = |m: u32| (m >> i) & 1 == 1;
        if b(required) && !b(done) { ok_steps = false; }
        if b(requested) { any = true; }
        if b(requested) && !b(online) { ok_online = false; }
        if b(requested) && b(busy) { ok_idle = false; }
    }
    ok_steps && any && ok_online && ok_idle
}

#[test]
fn dispatch_matches_bit_model_o1_o2() {
    let masks = [0u32, 1, 2, 3, 0x8000_0000, 0xFFFF_FFFF, 0x5555_5555, 0xAAAA_AAAA, 0x0F0F_0F0F];
    for &r in &masks { for &d in &masks { for &q in &masks { for &b in &masks { for &o in &masks {
        assert_eq!(dispatch(r, d, q, b, o), bit_model(r, d, q, b, o));
    }}}}}
}

fn repl_model(budget: u32, spent: u32, batch: u32, w: u32, already: bool) -> Option<u32> {
    let (budget, spent, batch, w) = (budget as u64, spent as u64, batch as u64, w as u64);
    if !already && (1..=100_000).contains(&budget) && spent <= budget
        && (100..=1000).contains(&batch) && (2..=8).contains(&w) && budget - spent >= batch * w
    { Some((budget - spent) as u32) } else { None }
}

#[test]
fn replacement_matches_o3() {
    let vals = [0u32, 1, 2, 7, 8, 9, 99, 100, 101, 999, 1000, 1001, 1600, 7999, 8000, 8001,
                99_999, 100_000, 100_001, u32::MAX];
    for &bu in &vals { for &sp in &vals { for &ba in &vals { for &w in &vals { for &a in &[false, true] {
        assert_eq!(replacement(bu, sp, ba, w, a), repl_model(bu, sp, ba, w, a));
    }}}}}
}

#[test]
fn replacement_once_with_truthful_flag() {
    let mut already = false;
    let mut granted = 0;
    for _ in 0..5 {
        if replacement(10_000, 0, 100, 2, already).is_some() { granted += 1; already = true; }
    }
    assert_eq!(granted, 1);
}

#[test]
fn advance_no_panic_on_edges() {
    for &i in &EDGE { for &p in &EDGE { for &sp in &EDGE { for &c in &EDGE { for &bu in &EDGE {
        for &co in &EDGE { for bits in 0..8u8 {
            let _ = advance(State { index: i, phase: p, spent: sp }, c, bu, co,
                            bits & 1 != 0, bits & 2 != 0, bits & 4 != 0);
    }}}}}}}
}

#[test]
fn advance_full_sweep_o5_o6() {
    let count = 3;
    let budget = 100;
    let mut s = State { index: 0, phase: 0, spent: 0 };
    let waves = [true, false, true];
    let mut charges = 0;
    while s.phase != 4 {
        let same = waves[s.index as usize];
        let next = advance(s, count, budget, 10, true, true, same).expect("step");
        if s.phase == 3 { charges += 1; assert_eq!(next.spent, s.spent + 10); }
        else { assert_eq!(next, State { phase: s.phase + 1, ..s }); }
        s = next;
        assert!(s.spent <= budget);
    }
    assert_eq!(charges, count);
    assert_eq!(s, State { index: 3, phase: 4, spent: 30 });
    assert_eq!(advance(s, count, budget, 1, true, true, true), None);
}

#[test]
fn advance_rejections() {
    let s3 = State { index: 0, phase: 3, spent: 0 };
    assert_eq!(advance(s3, 2, 10, 5, true, false, true), None); // unauthorized
    assert_eq!(advance(s3, 2, 10, 0, true, true, true), None); // zero cost
    assert_eq!(advance(s3, 2, 10, 11, true, true, true), None); // over budget
    assert_eq!(advance(s3, 2, 10, 5, false, true, true), None); // not eligible
    assert_eq!(advance(s3, 9, 10, 5, true, true, true), None); // count too large
    assert_eq!(advance(s3, 2, 100_001, 5, true, true, true), None); // budget too large
    assert_eq!(advance(s3, 2, 10, 5, true, true, false), Some(State { index: 1, phase: 0, spent: 5 }));
    assert_eq!(advance(s3, 2, 10, 5, true, true, true), Some(State { index: 1, phase: 2, spent: 5 }));
}
