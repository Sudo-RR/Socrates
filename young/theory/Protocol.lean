import Optics

namespace Young.Protocol

structure Bounds where
  lo : Nat
  hi : Nat

structure Input where
  w : Bounds
  l : Bounds
  d : Bounds
  p : Bounds
  b : Bounds
  slit : Nat
  events : Nat

inductive Command where
  | source (w : Bounds)
  | slits (width : Nat) (d : Bounds)
  | detector (l p b : Bounds)
  | acquire (n : Nat)

def valid (x : Bounds) : Prop := 1 ≤ x.lo ∧ x.lo ≤ x.hi ∧ x.hi ≤ 1000000

def domain (x : Input) : Prop :=
  valid x.w ∧ valid x.l ∧ valid x.d ∧ valid x.p ∧ valid x.b ∧
  1 ≤ x.slit ∧ x.slit < x.d.lo ∧ 1 ≤ x.events ∧ x.events ≤ 1000000 ∧
  x.b.lo % x.p.lo = 0

def admissible (x : Input) : Prop :=
  domain x ∧ 4*x.p.hi*x.d.hi ≤ x.w.lo*x.l.lo ∧ 5*x.w.hi*x.l.hi ≤ x.b.lo*x.d.lo

instance (x : Input) : Decidable (admissible x) := by
  unfold admissible domain valid
  infer_instance

def commands (x : Input) : List Command :=
  [.source x.w, .slits x.slit x.d, .detector x.l x.p x.b, .acquire x.events]

def compile (x : Input) : Option (Input × List Command) :=
  if admissible x then some (x, commands x) else none

theorem accepted (x y : Input) (ops : List Command) :
    compile x = some (y, ops) ↔ admissible x ∧ x = y ∧ commands x = ops := by
  by_cases h : admissible x <;> simp [compile, h]

theorem rejected (x : Input) : compile x = none ↔ ¬ admissible x := by
  by_cases h : admissible x <;> simp [compile, h]

theorem productsFit (k a b : Nat) (hk : k ≤ 5) (ha : a ≤ 1000000)
    (hb : b ≤ 1000000) : k*a*b < 2^64 := by
  exact lt_of_le_of_lt (Nat.mul_le_mul (Nat.mul_le_mul hk ha) hb) (by decide)

theorem compiled_period {x y : Input} {ops : List Command}
    (h : compile x = some (y, ops)) (wave : Wavelength) (l d p b : ℝ)
    (hw : (x.w.lo : ℝ) ≤ wave.val) (hw' : (wave.val : ℝ) ≤ x.w.hi)
    (hl : (x.l.lo : ℝ) ≤ l) (hl' : l ≤ x.l.hi)
    (hd : (x.d.lo : ℝ) ≤ d) (hd' : d ≤ x.d.hi)
    (hp : p ≤ x.p.hi) (hb : (x.b.lo : ℝ) ≤ b) :
    4 * p ≤ period wave l d ∧ 5 * period wave l d ≤ b := by
  obtain ⟨⟨dom, hs, hc⟩, _, _⟩ := (accepted x y ops).mp h
  have pos : 0 < x.d.lo := dom.2.2.1.1
  have hd0 : 0 < d := lt_of_lt_of_le (by exact_mod_cast pos : (0 : ℝ) < x.d.lo) hd
  exact robust_design wave l d p b x.w.lo x.w.hi x.l.lo x.l.hi x.d.lo x.d.hi x.p.hi x.b.lo
    hw hw' hl hl' hd hd' hd0 hp hb hs hc

end Young.Protocol
