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
