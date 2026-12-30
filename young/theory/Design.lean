import Std

namespace Young

-- Cross-multiplied conditions with wavelength in nm, distance in mm,
-- and all remaining lengths in µm. Positivity is a separate input check.
theorem sampling {w₀ w l₀ l p p₁ d d₁ : Nat}
    (hw : w₀ ≤ w) (hl : l₀ ≤ l) (hp : p ≤ p₁) (hd : d ≤ d₁)
    (gate : 4 * p₁ * d₁ ≤ w₀ * l₀) : 4 * p * d ≤ w * l :=
  Nat.le_trans (Nat.mul_le_mul (Nat.mul_le_mul_left 4 hp) hd)
    (Nat.le_trans gate (Nat.mul_le_mul hw hl))

theorem coverage {w w₁ l l₁ b₀ b d₀ d : Nat}
    (hw : w ≤ w₁) (hl : l ≤ l₁) (hb : b₀ ≤ b) (hd : d₀ ≤ d)
    (gate : 5 * w₁ * l₁ ≤ b₀ * d₀) : 5 * w * l ≤ b * d :=
  Nat.le_trans (Nat.mul_le_mul (Nat.mul_le_mul_left 5 hw) hl)
    (Nat.le_trans gate (Nat.mul_le_mul hb hd))

end Young
