# Conditional optical hypotheses

Use positive wavelength λ and rail length L, uniform far-field illumination and
small x/L. Write k = πx/(λL) in inverse micrometres. The coherent central
intensity is one. Shrinking a holds this reference fixed, ignoring power loss.

| ID | Young.Models declaration | Executable counterpart |
|---|---|---|
| H0 | landing, particles | equal source weights, slope density transported by the Jacobian 1/L |
| H1 | point | models.intensity for two paths in the narrow-width limit |
| H2 | finiteWave | models.intensity at visibility one |
| H3 | partialWave, incoherent | models.intensity at visibility v in [0,1], including zero |
| H4 | paths | models.intensity for n positive with phase i = 2idk |
| Linear tags | project, channel | ideal transverse fields, diagonal s = 1/√2 |
| Single photon | eventProbability | normalise nonnegative pixel weights with positive sum |

H0 requires an independently chosen normalised slope density. Zero visibility
retains the wave envelope. A matching spatial marginal alone cannot identify
photon statistics. Longitudinal alternatives remain proposed pending dynamics
and coupling. No refinement of floating-point arithmetic or hardware is proved.
Run lake env lean theories/Models.lean after lake build Young.
