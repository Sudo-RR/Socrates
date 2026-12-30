// Single-threaded browser instance. No network or hardware backend.
use std::{cell::RefCell, f64::consts::PI};

#[derive(Default)]
struct Bench {
    // wave nm, distance mm, slit centres, aperture and pixel pitch µm
    mode: u32,
    w: f64,
    l: f64,
    d: f64,
    a: f64,
    p: f64,
    seed: u32,
    bins: Vec<u32>,
    cdf: Vec<f64>,
    status: u32,
}
impl Bench {
    fn intensity(&self, y: f64) -> f64 {
        let u = PI * y / (self.w * self.l);
        let z = self.a * u;
        let envelope = if z.abs() < 1e-9 { 1.0 } else { z.sin() / z };
        // Conditioning on a hit removes the overall intensity factor.
        if self.mode == 0 {
            (envelope * (self.d * u).cos()).powi(2)
        } else {
            envelope.powi(2)
        }
    }
    fn setup(
        &mut self,
        w: u32,
        l: u32,
        d: u32,
        a: u32,
        p: u32,
        delta: u32,
        seed: u32,
        mode: u32,
    ) -> u32 {
        *self = Self {
            status: 4,
            ..Self::default()
        };
        if !(380..=780).contains(&w)
            || !(100..=4000).contains(&l)
            || !(100..=800).contains(&d)
            || !(5..=90).contains(&a)
            || !matches!(p, 25 | 50 | 100 | 125 | 200 | 250)
            || !matches!(delta, 10 | 20)
            || mode > 2
            || seed == 0
        {
            return 4;
        }
        self.w = w.into();
        self.l = l.into();
        self.d = d.into();
        self.a = a.into();
        self.p = p.into();
        self.seed = seed;
        self.mode = mode;
        // Independent mock of design checks, with fixed high-side tolerances.
        self.status = ((w * l < 4 * (p + 6) * (d + 4)) as u32)
            | (((5 * (w + 2) * (l + delta) > 30000 * d) as u32) << 1);
        let n = 30000 / p;
        self.bins = vec![0; n as usize];
        let mut total = 0.;
        for i in 0..n {
            // Integrate across each pixel with midpoint quadrature.
            for j in 0..32 {
                let y = (i as f64 + (j as f64 + 0.5) / 32.) * self.p - 15000.;
                total += self.intensity(y);
            }
            self.cdf.push(total);
        }
        for x in &mut self.cdf {
            *x /= total;
        }
        self.status
    }
    fn hit(&mut self) -> i32 {
        if self.status != 0 || self.cdf.is_empty() {
            return -1;
        }
        let mut x = self.seed;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        self.seed = x;
        let i = self.cdf.partition_point(|&v| v <= x as f64 / 4294967296.);
        self.bins[i] += 1;
        i as i32
    }
}
thread_local! {static LAB:RefCell<Bench>=RefCell::default();}
#[no_mangle]
pub extern "C" fn configure(
    w: u32,
    l: u32,
    d: u32,
    a: u32,
    p: u32,
    delta: u32,
    s: u32,
    mode: u32,
) -> u32 {
    LAB.with(|b| b.borrow_mut().setup(w, l, d, a, p, delta, s, mode))
}
#[no_mangle]
pub extern "C" fn hit() -> i32 {
    LAB.with(|b| b.borrow_mut().hit())
}
#[no_mangle]
pub extern "C" fn count(i: usize) -> u32 {
    LAB.with(|b| b.borrow().bins.get(i).copied().unwrap_or(0))
}
#[no_mangle]
pub extern "C" fn metric(i: u32) -> f64 {
    LAB.with(|b| {
        let b = b.borrow();
        match i {
            0 => b.w * b.l / b.d / 1000.,
            1 => b.w * b.l / ((b.d + 4.) * (b.p + 6.)),
            2 => 30000. * b.d / ((b.w + 2.) * (b.l + 20.)),
            _ => b.bins.len() as f64,
        }
    })
}
#[no_mangle]
pub extern "C" fn probability(i: usize) -> f64 {
    LAB.with(|b| {
        let b = b.borrow();
        if i >= b.cdf.len() {
            return 0.;
        }
        b.cdf[i] - if i == 0 { 0. } else { b.cdf[i - 1] }
    })
}
#[cfg(test)]
mod tests {
    fn setup(w: u32, l: u32, d: u32, a: u32, p: u32, delta: u32, s: u32) -> u32 {
        configure(w, l, d, a, p, delta, s, 0)
    }
    #[test]
    fn controls_remove_fringes() {
        for mode in [1, 2] {
            assert_eq!(configure(531, 990, 248, 40, 100, 20, 42, mode), 0);
            assert!(prob(139) > 0.9 * prob(149));
        }
    }
    use super::*;
    #[test]
    fn rejection() {
        for (l, code) in [(180, 1), (200, 1), (3000, 2), (990, 0)] {
            assert_eq!(setup(531, l, 248, 40, 100, 20, 42), code);
            assert_eq!(hit() < 0, code != 0);
        }
        assert_eq!(setup(531, 990, 248, 40, 0, 20, 42), 4);
        assert_eq!(hit(), -1);
    }
    #[test]
    fn optics() {
        setup(531, 990, 248, 40, 100, 20, 42);
        assert!(((0..300).map(prob).sum::<f64>() - 1.).abs() < 1e-10);
        for i in 0..150 {
            assert!((prob(i) - prob(299 - i)).abs() < 1e-12);
        }
        assert!(prob(149) > 20. * prob(139));
    }
    fn prob(i: usize) -> f64 {
        probability(i)
    }
    #[test]
    fn replay() {
        let run = || {
            setup(531, 990, 248, 40, 100, 20, 42);
            (0..10000).map(|_| hit()).collect::<Vec<_>>()
        };
        assert_eq!(run(), run());
        assert_eq!((0..300).map(|i| count(i)).sum::<u32>(), 10000);
    }
}

// Virtual devices for the automated campaign. A fresh Wasm instance owns a bench.
#[derive(Default)]
struct Instruments {
    distance: u32,
    separation: u32,
    aperture: u32,
    pitch: u32,
    wavelength: u32,
    remaining: u32,
    armed: bool,
}
thread_local! {static DEVICES:RefCell<Instruments>=RefCell::default();}
#[no_mangle]
pub extern "C" fn mount(l: u32, d: u32, a: u32, p: u32) -> u32 {
    DEVICES.with(|dev| {
        *dev.borrow_mut() = Instruments::default();
        if !(100..=4000).contains(&l)
            || !(100..=800).contains(&d)
            || !(5..=90).contains(&a)
            || !matches!(p, 25 | 50 | 100 | 125 | 200 | 250)
        {
            return 0;
        }
        *dev.borrow_mut() = Instruments {
            distance: l,
            separation: d,
            aperture: a,
            pitch: p,
            ..Default::default()
        };
        1
    })
}
#[no_mangle]
pub extern "C" fn calibrate(dark_counts: u32, valid_for: u32) -> u32 {
    DEVICES.with(|dev| {
        let mut s = dev.borrow_mut();
        s.armed = false;
        s.remaining = 0;
        if s.pitch == 0 || dark_counts > 2 || valid_for == 0 || valid_for > 100000 {
            return 0;
        }
        s.remaining = valid_for;
        1
    })
}
#[no_mangle]
pub extern "C" fn tune(w: u32, seed: u32) -> u32 {
    DEVICES.with(|dev| {
        let mut s = dev.borrow_mut();
        s.wavelength = w;
        s.armed = s.remaining > 0
            && configure(
                w,
                s.distance,
                s.separation,
                s.aperture,
                s.pitch,
                20,
                seed,
                0,
            ) == 0;
        s.armed as u32
    })
}
#[no_mangle]
pub extern "C" fn expose(n: u32) -> u32 {
    DEVICES.with(|dev| {
        let mut s = dev.borrow_mut();
        if !s.armed || n == 0 || n > s.remaining {
            return 0;
        }
        s.remaining -= n;
        for _ in 0..n {
            if hit() < 0 {
                return 0;
            }
        }
        1
    })
}
#[no_mangle]
pub extern "C" fn disarm() {
    DEVICES.with(|dev| *dev.borrow_mut() = Instruments::default())
}

// Estimate spatial frequency from counts alone over 5..60 cycles per detector.
// No optical prediction enters the scan. Report mm per cycle.
#[no_mangle]
pub extern "C" fn estimate_mm() -> f64 {
    LAB.with(|lab| {
        let b = lab.borrow();
        if b.bins.iter().all(|&x| x == 0) {
            return 0.;
        }
        let mut best = (0., 0.);
        for k in 50..=600.min(b.bins.len() * 5) {
            let cycles = k as f64 / 10.;
            let (mut x, mut y) = (0., 0.);
            for (j, &n) in b.bins.iter().enumerate() {
                let (sin, cos) = (2. * PI * cycles * j as f64 / b.bins.len() as f64).sin_cos();
                x += cos * n as f64;
                y += sin * n as f64;
            }
            let power = x * x + y * y;
            if power > best.0 {
                best = (power, 30. / cycles);
            }
        }
        best.1
    })
}
#[test]
fn device_interlocks() {
    disarm();
    assert_eq!(expose(1), 0);
    assert_eq!(mount(990, 248, 40, 100), 1);
    assert_eq!(calibrate(3, 10000), 0);
    assert_eq!(tune(531, 42), 0);
    assert_eq!(calibrate(0, 10000), 1);
    assert_eq!(tune(531, 42), 1);
    assert_eq!(expose(10000), 1);
    assert_eq!(expose(1), 0);
    assert!((estimate_mm() - metric(0)).abs() < 0.1);
    disarm();
    assert_eq!(expose(1), 0);
}

// Fixed imaging station. The controller cannot change its optics.
#[no_mangle]
pub extern "C" fn mount_fixed() -> u32 {
    mount(990, 248, 40, 50)
}
