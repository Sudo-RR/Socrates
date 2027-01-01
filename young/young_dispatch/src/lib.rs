//! Stage 3 dispatch and recovery policy (ORCHESTRATION.md, O1-O6).
//!
//! Pure decision functions evaluated by the host under its own scheduler lock.
//! The crate has no dependencies, no unsafe code, no I/O and no global state.
//! Every arithmetic operation is guarded so that no overflow, wraparound or
//! panic can occur for any `u32` input (overflow checks stay enabled in both
//! the dev and release profiles).
#![forbid(unsafe_code)]

/// Sweep state: `index` of the current request, `phase`
/// (0 tune, 1 settle, 2 position, 3 expose, 4 finished) and `spent` budget.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct State {
    pub index: u32,
    pub phase: u32,
    pub spent: u32,
}

/// Largest admissible budget (O3, O5).
const MAX_BUDGET: u32 = 100_000;

/// O5: one single-sweep transition.
///
/// Returns `None` unless `eligible`, `count` in 1..=8, `s.index < count`,
/// `s.phase <= 3`, `budget` in 1..=100000 and `s.spent <= budget`.
/// Phases 0..=2 increment only the phase. Phase 3 requires `authorized` and
/// `cost` in 1..=budget-spent; it increments the index, charges `cost` once
/// and moves to phase 4 when the index reaches `count`, otherwise to phase 2
/// when `same_wave` and to phase 0 on a wavelength change.
pub fn advance(
    s: State,
    count: u32,
    budget: u32,
    cost: u32,
    eligible: bool,
    authorized: bool,
    same_wave: bool,
) -> Option<State> {
    if !eligible {
        return None;
    }
    if count < 1 || count > 8 {
        return None;
    }
    if s.index >= count {
        return None;
    }
    if s.phase > 3 {
        return None;
    }
    if budget < 1 || budget > MAX_BUDGET {
        return None;
    }
    if s.spent > budget {
        return None;
    }
    if s.phase < 3 {
        // phase <= 2, so phase + 1 <= 3 cannot overflow.
        return Some(State {
            index: s.index,
            phase: s.phase + 1,
            spent: s.spent,
        });
    }
    // Expose phase (phase == 3).
    if !authorized {
        return None;
    }
    // spent <= budget, so the subtraction cannot wrap.
    let remaining = budget - s.spent;
    if cost < 1 || cost > remaining {
        return None;
    }
    // index < count <= 8 and spent + cost <= budget <= 100000.
    let index = s.index + 1;
    let spent = s.spent + cost;
    let phase = if index == count {
        4
    } else if same_wave {
        2
    } else {
        0
    };
    Some(State {
        index,
        phase,
        spent,
    })
}

/// O1/O2: one atomic eligibility decision.
///
/// `required` and `done` are step masks (predecessor and completed steps);
/// `requested`, `busy_elsewhere` and `online` are device masks. Dispatch
/// succeeds exactly when every required step is done, at least one device is
/// requested, every requested device is online and no requested device is
/// busy elsewhere.
pub fn dispatch(required: u32, done: u32, requested: u32, busy_elsewhere: u32, online: u32) -> bool {
    let steps_done = (required & !done) == 0;
    let some_request = requested != 0;
    let all_online = (requested & !online) == 0;
    let none_busy = (requested & busy_elsewhere) == 0;
    steps_done && some_request && all_online && none_busy
}

/// O3: at most one replacement, under a truthful history flag.
///
/// Returns `Some(budget - spent)` iff `already_replaced` is false, `budget` is
/// in 1..=100000, `spent <= budget`, `batch` is in 100..=1000, `wavelengths`
/// is in 2..=8 and `budget - spent >= batch * wavelengths`; otherwise `None`.
pub fn replacement(
    budget: u32,
    spent: u32,
    batch: u32,
    wavelengths: u32,
    already_replaced: bool,
) -> Option<u32> {
    if already_replaced {
        return None;
    }
    if budget < 1 || budget > MAX_BUDGET {
        return None;
    }
    if spent > budget {
        return None;
    }
    if batch < 100 || batch > 1000 {
        return None;
    }
    if wavelengths < 2 || wavelengths > 8 {
        return None;
    }
    // spent <= budget, so no wraparound.
    let remaining = budget - spent;
    // batch <= 1000 and wavelengths <= 8, so the product is at most 8000.
    let needed = batch * wavelengths;
    if remaining >= needed {
        Some(remaining)
    } else {
        None
    }
}
