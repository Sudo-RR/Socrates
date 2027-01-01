import Protocol
import Envelope

namespace Young.Bridge

-- Verbatim natural-number fragment of Aristotle's Spec/YoungProtocol.lean.
structure RangeM where
  lo : ℕ
  hi : ℕ
  deriving DecidableEq, Repr

/-- A Rust `Design` value: five `Range` fields and the
`u32` fields `slit_um` and `events`, as natural numbers.
Units: wavelength nm, distance mm, other lengths µm. -/
structure DesignM where
  wave_nm : RangeM
  distance_mm : RangeM
  separation_um : RangeM
  pitch_um : RangeM
  width_um : RangeM
  slit_um : ℕ
  events : ℕ
  deriving DecidableEq, Repr
abbrev railOK (L d a : ℕ) : Prop :=
  100 ≤ L ∧ L + 20 ≤ 4000 ∧ 5 ≤ a ∧ a ≤ 90 ∧ a < d ∧
  100 ≤ d ∧ d + 4 ≤ 800
abbrev theoryHyps (d : DesignM) : Prop :=
  -- every range is valid: 1 ≤ lo ≤ hi ≤ 1000000
  (1 ≤ d.wave_nm.lo ∧ d.wave_nm.lo ≤ d.wave_nm.hi ∧
    d.wave_nm.hi ≤ 1000000) ∧
  (1 ≤ d.distance_mm.lo ∧ d.distance_mm.lo ≤ d.distance_mm.hi ∧
    d.distance_mm.hi ≤ 1000000) ∧
  (1 ≤ d.separation_um.lo ∧
    d.separation_um.lo ≤ d.separation_um.hi ∧
    d.separation_um.hi ≤ 1000000) ∧
  (1 ≤ d.pitch_um.lo ∧ d.pitch_um.lo ≤ d.pitch_um.hi ∧
    d.pitch_um.hi ≤ 1000000) ∧
  (1 ≤ d.width_um.lo ∧ d.width_um.lo ≤ d.width_um.hi ∧
    d.width_um.hi ≤ 1000000) ∧
  -- 1 ≤ slit_um < separation_um.lo (and slit ≤ 10^6)
  1 ≤ d.slit_um ∧ d.slit_um < d.separation_um.lo ∧
  d.slit_um ≤ 1000000 ∧
  -- 1 ≤ events ≤ 1000000
  1 ≤ d.events ∧ d.events ≤ 1000000 ∧
  -- pitch_um.lo divides width_um.lo
  d.width_um.lo % d.pitch_um.lo = 0 ∧
  -- the separation is positive
  0 < d.separation_um.lo ∧
  -- sampling: 4·p₁·d₁ ≤ w₀·l₀
  4 * d.pitch_um.hi * d.separation_um.hi ≤
    d.wave_nm.lo * d.distance_mm.lo ∧
  -- coverage: 5·w₁·l₁ ≤ b₀·d₀
  5 * d.wave_nm.hi * d.distance_mm.hi ≤
    d.width_um.lo * d.separation_um.lo

def bounds (r : RangeM) : Protocol.Bounds := ⟨r.lo, r.hi⟩

def input (d : DesignM) : Protocol.Input :=
  ⟨bounds d.wave_nm, bounds d.distance_mm, bounds d.separation_um,
   bounds d.pitch_um, bounds d.width_um, d.slit_um, d.events⟩

theorem mechanical (l d a : ℕ) : railOK l d a ↔ Mechanical l d a := Iff.rfl

theorem admitted {d : DesignM} (h : theoryHyps d) : Protocol.admissible (input d) := by
  obtain ⟨w,l,s,p,b,a,lt,_,e,f,m,_,sample,cover⟩ := h
  exact ⟨⟨w,l,s,p,b,a,lt,e,f,m⟩,sample,cover⟩

theorem compiled {d : DesignM} (h : theoryHyps d) :
    Protocol.compile (input d) = some (input d, Protocol.commands (input d)) :=
  (Protocol.accepted _ _ _).mpr ⟨admitted h, rfl, rfl⟩

theorem optical {d : DesignM} (h : theoryHyps d)
    (wave : Wavelength) (l s p b : ℝ)
    (hw : (d.wave_nm.lo : ℝ) ≤ wave.val) (hw' : (wave.val : ℝ) ≤ d.wave_nm.hi)
    (hl : (d.distance_mm.lo : ℝ) ≤ l) (hl' : l ≤ d.distance_mm.hi)
    (hs : (d.separation_um.lo : ℝ) ≤ s) (hs' : s ≤ d.separation_um.hi)
    (hp : p ≤ d.pitch_um.hi) (hb : (d.width_um.lo : ℝ) ≤ b) :
    4 * p ≤ period wave l s ∧ 5 * period wave l s ≤ b :=
  Protocol.compiled_period (compiled h) wave l s p b hw hw' hl hl' hs hs' hp hb

end Young.Bridge

namespace Young.ExecutionBridge

-- Natural-number predicates from Stage 2 Spec/YoungExecution.lean, lines 136–151.
abbrev mechanicalOK (l d a : ℕ) : Prop :=
  100 ≤ l ∧ l + 20 ≤ 4000 ∧ 5 ≤ a ∧ a ≤ 90 ∧ a < d ∧
  100 ≤ d ∧ d + 4 ≤ 800
abbrev envelopeOK (u k t : ℕ) : Prop :=
  1 ≤ u ∧ u ≤ 1000 ∧ (k = 1 ∨ k = 100) ∧ 1 ≤ t ∧ t ≤ 500 ∧
  4 * u < 2000 * k ∧ 4 * u * t < 50000 * k ∧
  8 * u * t < 30000 * k

theorem rail_equiv (l d a : ℕ) : mechanicalOK l d a ↔ Mechanical l d a := Iff.rfl

theorem exposure_equiv (u k t : ℕ) : envelopeOK u k t ↔ EnvelopeOK u k t := Iff.rfl

-- Synthetic exposure only. The guard-to-predicate step is external.
theorem guarded_exposure {u k t : ℕ} (h : envelopeOK u k t) (A F y : ℝ) :
    intensity (8 * (u : ℝ) / k) A F y * t < 30000 :=
  detector_exposure_bound (by positivity) (by positivity)
    (charge_bound ((exposure_equiv u k t).mp h)) A F y

end Young.ExecutionBridge
