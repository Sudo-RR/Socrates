import Optics
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds

namespace Young
noncomputable section

def aperture (x : ℝ) : ℝ := if x = 0 then 1 else Real.sin x / x

def carrier (y F : ℝ) : ℝ := Real.cos (Real.pi * (y / F)) ^ 2

/-- Stipulated far-field law. A is the first diffraction zero and F the carrier period. -/
def intensity (peak A F y : ℝ) : ℝ :=
  peak * (aperture (Real.pi * (y / A)) ^ 2 * carrier y F)

theorem aperture_bound (x : ℝ) : |aperture x| ≤ 1 := by
  unfold aperture
  split
  · simp
  · rename_i hx
    rw [abs_div]
    exact (div_le_one (abs_pos.mpr hx)).2 Real.abs_sin_le_abs

theorem intensity_nonnegative {peak : ℝ} (h : 0 ≤ peak) (A F y : ℝ) :
    0 ≤ intensity peak A F y :=
  mul_nonneg h (mul_nonneg (sq_nonneg _) (sq_nonneg _))

theorem intensity_upper_bound {peak : ℝ} (h : 0 ≤ peak) (A F y : ℝ) :
    intensity peak A F y ≤ peak := by
  have unit : ∀ z : ℝ, |z| ≤ 1 → z ^ 2 ≤ 1 := by
    intro z hz
    have hz' : |z| ≤ |(1 : ℝ)| := by simpa using hz
    simpa using sq_le_sq.mpr hz'
  unfold intensity carrier
  exact mul_le_of_le_one_right h
    (le_trans (mul_le_of_le_one_right (sq_nonneg _) (unit _ (Real.abs_cos_le_one _)))
      (unit _ (aperture_bound _)))

theorem central_maximum (peak A F : ℝ) : intensity peak A F 0 = peak := by
  simp [intensity, aperture, carrier]

theorem fringe_period (y F : ℝ) (h : F ≠ 0) :
    carrier (y + F) F = carrier y F := by
  unfold carrier
  rw [add_div, div_self h, mul_add, mul_one, Real.cos_add_pi, neg_sq]

theorem detector_exposure_bound {peak t limit : ℝ} (hp : 0 ≤ peak)
    (ht : 0 ≤ t) (gate : peak * t < limit) (A F y : ℝ) :
    intensity peak A F y * t < limit :=
  lt_of_le_of_lt (mul_le_mul_of_nonneg_right (intensity_upper_bound hp A F y) ht) gate

end
end Young

namespace Young
/-- Virtual rail endpoints, including travel tolerance. -/
def Mechanical (l d a : ℕ) : Prop :=
  100 ≤ l ∧ l + 20 ≤ 4000 ∧ 5 ≤ a ∧ a ≤ 90 ∧ a < d ∧ 100 ≤ d ∧ d + 4 ≤ 800

theorem mechanical_admissibility {l d a l' d' : ℕ} (m : Mechanical l d a)
    (hl : l ≤ l') (hu : l' ≤ l + 20) (hd : d ≤ d') (hv : d' ≤ d + 4) :
    100 ≤ l' ∧ l' ≤ 4000 ∧ a < d' ∧ d' ≤ 800 := by
  unfold Mechanical at m
  omega

/-- Synthetic detector only. k is an attenuation divisor, u is peak input,
    t is milliseconds. One dose unit gives two charge units. -/
def EnvelopeOK (u k t : ℕ) : Prop :=
  1 ≤ u ∧ u ≤ 1000 ∧ (k = 1 ∨ k = 100) ∧ 1 ≤ t ∧ t ≤ 500 ∧
  4 * u < 2000 * k ∧ 4 * u * t < 50000 * k ∧ 8 * u * t < 30000 * k

theorem charge_bound {u k t : ℕ} (gate : EnvelopeOK u k t) :
    (8 * (u : ℝ) / k) * t < 30000 := by
  obtain ⟨_, _, hk, _, _, _, _, h⟩ := gate
  have pos : 0 < k := by omega
  rw [div_mul_eq_mul_div]
  apply (div_lt_iff₀ (by exact_mod_cast pos : (0 : ℝ) < k)).2
  exact_mod_cast h
end Young
