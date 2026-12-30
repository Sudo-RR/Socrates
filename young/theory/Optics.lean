import Design
import Physlib.Optics.Wavelength

namespace Young

/-- The numerical wavelength is in nm. Distance is in mm and separation
in µm, so the stipulated paraxial fringe period is in µm. -/
noncomputable def period (wave : Wavelength) (distance separation : ℝ) : ℝ :=
  (wave.val : ℝ) * distance / separation

/-- An integer certificate suffices even for *continuous* variation
between endpoints. This is conditional on the optical model. -/
theorem robust_design (wave : Wavelength) (l d p b : ℝ)
    (wMin wMax lMin lMax dMin dMax pMax bMin : ℕ)
    (hw : (wMin : ℝ) ≤ wave.val) (hw' : (wave.val : ℝ) ≤ wMax)
    (hl : (lMin : ℝ) ≤ l) (hl' : l ≤ lMax)
    (hd : (dMin : ℝ) ≤ d) (hd' : d ≤ dMax) (hd0 : 0 < d)
    (hp : p ≤ pMax) (hb : (bMin : ℝ) ≤ b)
    (hs : 4 * pMax * dMax ≤ wMin * lMin)
    (hc : 5 * wMax * lMax ≤ bMin * dMin) :
    4 * p ≤ period wave l d ∧ 5 * period wave l d ≤ b := by
  have hl0 : 0 ≤ l := le_trans (Nat.cast_nonneg _) hl
  constructor
  · apply (le_div_iff₀ hd0).2
    calc
      _ ≤ 4 * (pMax : ℝ) * dMax :=
        mul_le_mul (mul_le_mul_of_nonneg_left hp (by positivity)) hd' hd0.le (by positivity)
      _ ≤ (wMin : ℝ) * lMin := by exact_mod_cast hs
      _ ≤ _ := mul_le_mul hw hl (by positivity) (by positivity)
  · unfold period
    rw [← mul_div_assoc, ← mul_assoc]
    apply (div_le_iff₀ hd0).2
    calc
      _ ≤ 5 * (wMax : ℝ) * lMax :=
        mul_le_mul (mul_le_mul_of_nonneg_left hw' (by positivity)) hl' hl0 (by positivity)
      _ ≤ (bMin : ℝ) * dMin := by exact_mod_cast hc
      _ ≤ _ := mul_le_mul hb hd (by positivity) (le_trans (Nat.cast_nonneg _) hb)

end Young
