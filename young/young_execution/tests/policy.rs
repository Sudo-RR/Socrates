//! Executable tests only. These are not proofs; the formal results are
//! reported separately.
use young_execution::*;

fn allow_ref(online: bool, mounted: bool, tuned: bool, dark: u32,
             valid_for: u32, spent: u32, budget: u32, batch: u32) -> bool {
    let total = spent as u128 + batch as u128;
    online && mounted && tuned && dark <= 2
        && (1..=100_000).contains(&valid_for) && (1..=100_000).contains(&budget)
        && batch > 0 && total <= valid_for as u128 && total <= budget as u128
}

fn mech_ref(l: u32, d: u32, a: u32) -> bool {
    let (l, d, a) = (l as u128, d as u128, a as u128);
    100 <= l && l + 20 <= 4000 && 5 <= a && a <= 90 && a < d && 100 <= d && d + 4 <= 800
}

fn guard_ref(c: Command, s: Live) -> u32 {
    let dom = (400..=700).contains(&c.w) && (1..=1000).contains(&c.power)
        && (c.divisor == 1 || c.divisor == 100) && (1..=500).contains(&c.ms);
    if !dom { return 1; }
    let (u, k, t) = (c.power as u128, c.divisor as u128, c.ms as u128);
    let mut m = 0;
    if !mech_ref(c.l, c.d, c.a) { m += 2; }
    if !(s.online && s.mounted && s.tuned && s.interlock && s.settled) { m += 4; }
    if s.filter != c.divisor || s.wavelength != c.w { m += 8; }
    if s.dark > 2 || s.remaining < c.ms || s.remaining > 500 { m += 16; }
    if 4 * u >= 2000 * k { m += 32; }
    if 4 * u * t >= 50000 * k { m += 64; }
    if 8 * u * t >= 30000 * k { m += 128; }
    m
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        self.0 >> 11
    }
    fn pick(&mut self, choices: &[u32]) -> u32 {
        if self.next() % 4 == 0 { self.next() as u32 } else { choices[(self.next() as usize) % choices.len()] }
    }
    fn b(&mut self) -> bool { self.next() % 5 != 0 }
}

const EDGES: &[u32] = &[0, 1, 2, 3, 4, 5, 90, 91, 99, 100, 101, 399, 400, 499, 500, 501, 699, 700,
    701, 779, 780, 796, 797, 799, 800, 999, 1000, 1001, 3979, 3980, 3981, 4000, 99_999, 100_000,
    100_001, u32::MAX - 1, u32::MAX];

#[test]
fn allow_examples() {
    assert!(allow(true, true, true, 2, 100_000, 99_999, 100_000, 1));
    assert!(allow(true, true, true, 0, 10, 0, 10, 10)); // equality is legal
    assert!(!allow(true, true, true, 0, 10, 1, 10, 10));
    assert!(!allow(true, true, true, 0, 10, u32::MAX, 10, u32::MAX)); // no wraparound
    assert!(!allow(true, true, true, 0, 100_000, u32::MAX, 100_000, 1));
    assert!(!allow(true, true, true, 0, 10, 0, 10, 0));
    assert!(!allow(true, true, false, 0, 10, 0, 10, 1));
    assert!(!allow(true, true, true, 3, 10, 0, 10, 1));
    assert!(!allow(true, true, true, 0, 0, 0, 10, 1));
    assert!(!allow(true, true, true, 0, 100_001, 0, 10, 1));
    assert!(!allow(u32::MAX > 0, true, true, u32::MAX, u32::MAX, u32::MAX, u32::MAX, u32::MAX));
}

#[test]
fn allow_matches_reference() {
    let mut r = Rng(1);
    for _ in 0..2_000_000 {
        let a = (r.b(), r.b(), r.b(), r.pick(EDGES), r.pick(EDGES), r.pick(EDGES), r.pick(EDGES), r.pick(EDGES));
        assert_eq!(allow(a.0, a.1, a.2, a.3, a.4, a.5, a.6, a.7), allow_ref(a.0, a.1, a.2, a.3, a.4, a.5, a.6, a.7), "{:?}", a);
    }
}

#[test]
fn guard_examples() {
    let c = Command { w: 500, l: 1000, d: 200, a: 50, power: 100, divisor: 1, ms: 10 };
    let s = Live { online: true, mounted: true, tuned: true, interlock: true, settled: true,
                   dark: 0, remaining: 100, filter: 1, wavelength: 500 };
    assert_eq!(guard(c, s), 0);
    // domain failure returns 1 alone, even with other failures present
    assert_eq!(guard(Command { w: 399, ..c }, Live { online: false, ..s }), 1);
    assert_eq!(guard(Command { divisor: 10, ..c }, s), 1);
    assert_eq!(guard(Command { ms: 0, ..c }, s), 1);
    // maximal inputs
    let cmax = Command { w: 700, l: u32::MAX, d: u32::MAX, a: u32::MAX, power: 1000, divisor: 100, ms: 500 };
    let smax = Live { online: false, mounted: false, tuned: false, interlock: false, settled: false,
                      dark: u32::MAX, remaining: u32::MAX, filter: u32::MAX, wavelength: u32::MAX };
    assert_eq!(guard(cmax, smax), 2 | 4 | 8 | 16 | 128); // 4ut = 2e6 < 5e6 = 50000k
    assert_eq!(guard(Command { power: 1000, divisor: 1, ms: 500, ..c }, s), 32 | 64 | 128 | 16);
    assert_eq!(guard(Command { w: u32::MAX, l: u32::MAX, d: u32::MAX, a: u32::MAX, power: u32::MAX, divisor: u32::MAX, ms: u32::MAX }, smax), 1);
}

#[test]
fn guard_matches_reference() {
    let mut r = Rng(7);
    for _ in 0..2_000_000 {
        let c = Command { w: r.pick(EDGES), l: r.pick(EDGES), d: r.pick(EDGES), a: r.pick(EDGES),
                          power: r.pick(EDGES), divisor: r.pick(EDGES), ms: r.pick(EDGES) };
        let s = Live { online: r.b(), mounted: r.b(), tuned: r.b(), interlock: r.b(), settled: r.b(),
                       dark: r.pick(EDGES), remaining: r.pick(EDGES), filter: r.pick(EDGES), wavelength: r.pick(EDGES) };
        assert_eq!(guard(c, s), guard_ref(c, s), "{:?} {:?}", c, s);
    }
}
