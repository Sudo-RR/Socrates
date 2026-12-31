"""Emit kernel-checked examples for the existing offline acceptance vectors."""
from acceptance import vectors

print("import Protocol\nopen Young.Protocol")
for i, (_, design, expected) in enumerate(vectors()):
    bounds = ", ".join("⟨%d, %d⟩" % tuple(design[k]) for k in
                      ("wave_nm", "distance_mm", "separation_um", "pitch_um", "width_um"))
    print(f"def case{i} : Input := ⟨{bounds}, {design['slit_um']}, {design['events']}⟩")
    print(f"example : decide (admissible case{i}) = {str(expected).lower()} := by decide")
