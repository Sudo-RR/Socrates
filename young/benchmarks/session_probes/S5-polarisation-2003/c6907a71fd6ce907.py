# Session-authored probe v2: subtract the dark level scaled by exposure, then
# fit pixel-averaged shapes for the declared slit count and compare
#   envelope only  |  envelope x (1 + fringes)  |  fringes without envelope.
# Reports fringe contrast so a marked (polarised) run can be compared with an
# unmarked one; proposes only terms the chi-square drops demand.
x, y, dark = data["x"], data["y"], data["dark"]
m = data["meta"]
scale = m["wavelength_nm"]*m["distance_mm"]
n = m.get("slits") or 2
de = m.get("dark_exposure_ms")
level = float(np.mean(dark))*m["exposure_ms"]/de if len(dark) and de else 0.0
sig = y - level
u = (np.arange(8) + 0.5)/8 - 0.5
xs = x[:, None] + u[None, :]*m["pitch_um"]
k = np.pi*xs/scale
z = m["slit_um"]*k
s = np.where(np.abs(z) < 1e-12, 1.0, np.sin(z)/np.where(z == 0, 1.0, z))**2
harm = [np.cos(2*j*m["separation_um"]*k) for j in range(1, n)]
env = s.mean(1)
one = np.ones_like(sig)
w = 1.0/np.maximum(y, 1.0)


def fit(columns):
    X = np.stack(columns, 1)
    W = np.sqrt(w)[:, None]
    coef = np.linalg.lstsq(X*W, sig*np.sqrt(w), rcond=None)[0]
    r = sig - X @ coef
    return coef, float(np.sum(w*r*r))


flat = fit([one])
envelope = fit([env])
fringes = fit([env] + [(s*h).mean(1) for h in harm]) if harm else envelope
point = fit([one] + [h.mean(1) for h in harm]) if harm else flat
contrast = float(fringes[0][1]/fringes[0][0]) if harm and abs(fringes[0][0]) > 1e-12 else 0.0
proposals = []
if harm and envelope[1] - fringes[1] > 9:
    proposals.append(dict(function="cos", multiple=2, length="d", role="term"))
if min(flat[1], point[1]) - min(envelope[1], fringes[1]) > 9:
    proposals.append(dict(function="sinc2", multiple=1, length="a", role="envelope"))
result = dict(observables=dict(dark_level_adu=level, chi2_flat=flat[1], chi2_envelope=envelope[1],
                               chi2_envelope_fringes=fringes[1], chi2_point_fringes=point[1],
                               fringe_contrast=contrast, slits=float(n),
                               marked=float(m.get("tag_deg") not in (None, 0)),
                               analysed=float(m.get("analyser_deg") is not None)),
              proposals=proposals)
