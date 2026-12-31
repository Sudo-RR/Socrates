import Envelope
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

/-! Conditional real-arithmetic lemmas. These do not certify a solver or a device. -/
namespace Interferometer

/-- G1. Whole-millimetre wall and shoulder constraints. -/
theorem radial_margin {b d f : ℕ} (wall : b + 4 ≤ d) (lip : d + 4 ≤ f) :
    2 ≤ (d - b) / 2 ∧ 2 ≤ (f - d) / 2 := by
  omega

/-- T1. A local induction step for the transient tridiagonal sweep. -/
theorem pivot {left right sink capacity prior : ℝ}
    (hl : 0 ≤ left) (hr : 0 ≤ right) (hs : 0 ≤ sink)
    (hc : 0 < capacity) (hp : prior ≤ 1) :
    0 < left + right + sink + capacity - left * prior ∧
    right / (left + right + sink + capacity - left * prior) ≤ 1 := by
  have bound := mul_le_of_le_one_right hl hp
  have h : right < left + right + sink + capacity - left * prior := by linarith
  have pos := lt_of_le_of_lt hr h
  exact ⟨pos, (div_le_one pos).mpr h.le⟩

/-- T2. One contribution to free axial expansion. -/
theorem expansion {a length rise limit : ℝ} (ha : 0 ≤ a) (hl : 0 ≤ length)
    (hr : 0 ≤ rise) (hb : rise ≤ limit) :
    0 ≤ a * length * rise ∧ a * length * rise ≤ a * length * limit :=
  ⟨mul_nonneg (mul_nonneg ha hl) hr, mul_le_mul_of_nonneg_left hb (mul_nonneg ha hl)⟩

/-- C1. Output clamp and trip override at a single sample. -/
theorem heater (trip : Bool) (demand cap : ℝ) (hc : 0 ≤ cap) :
    let q := if trip then (0 : ℝ) else min cap (max 0 demand)
    0 ≤ q ∧ q ≤ cap ∧ (trip = true → q = 0) := by
  cases trip
  · simp only [Bool.false_eq_true, if_false, false_implies, and_true]
    exact ⟨le_min hc (le_max_left _ _), min_le_left _ _⟩
  · simp [hc]

/-- O1. Same-port two-beam intensity under the stated amplitude budget. -/
theorem return_power {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) (budget : a+b ≤ 1)
    (angle phase z : ℝ) :
    let power := Young.aperture z ^ 2 *
      (a^2 + b^2 + 2*a*b*(Real.cos angle * Real.cos phase))
    0 ≤ power ∧ power ≤ 1 := by
  have cross : 0 ≤ 2*a*b := mul_nonneg (mul_nonneg (by norm_num) ha) hb
  have hc : |Real.cos angle * Real.cos phase| ≤ 1 := by
    rw [abs_mul]
    exact le_trans (mul_le_of_le_one_right (abs_nonneg _) (Real.abs_cos_le_one _))
      (Real.abs_cos_le_one _)
  have lower := mul_le_mul_of_nonneg_left (abs_le.mp hc).1 cross
  have upper := mul_le_mul_of_nonneg_left (abs_le.mp hc).2 cross
  have hsum : (a+b)^2 ≤ 1 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr budget) (show 0 ≤ 1+(a+b) by linarith)]
  have lo : 0 ≤ a^2 + b^2 + 2*a*b*(Real.cos angle * Real.cos phase) := by
    nlinarith [sq_nonneg (a-b)]
  have hi : a^2 + b^2 + 2*a*b*(Real.cos angle * Real.cos phase) ≤ 1 := by
    nlinarith
  have h : |Young.aperture z| ≤ |(1 : ℝ)| := by simpa using Young.aperture_bound z
  have hsq : Young.aperture z ^ 2 ≤ 1 := by simpa using sq_le_sq.mpr h
  exact ⟨mul_nonneg (sq_nonneg _) lo,
    le_trans (mul_le_of_le_one_right (sq_nonneg _) hi) hsq⟩

end Interferometer
