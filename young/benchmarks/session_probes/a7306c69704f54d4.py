# Session-authored probe: pixel-averaged linear fits of three rival shapes,
#   A,  A*s,  A*s + B*s*cos(2dk)   (s = sinc^2(ak), plus a free offset),
# then propose only the terms the residuals demand.
x, y = data["x"], data["y"]
m = data["meta"]
scale = m["wavelength_nm"]*m["distance_mm"]
p = m["pitch_um"]
u = (np.arange(8) + 0.5)/8 - 0.5
xs = x[:, None] + u[None, :]*p
k = np.pi*xs/scale
z = m["slit_um"]*k
s = np.where(np.abs(z) < 1e-12, 1.0, np.sin(z)/np.where(z == 0, 1.0, z))**2
c = np.cos(2*m["separation_um"]*k)
env = s.mean(1)
fr = (s*c).mean(1)
cos_only = c.mean(1)
one = np.ones_like(y)
w = 1.0/np.maximum(y, 1.0)          # Poisson weights


def fit(columns):
    X = np.stack(columns, 1)
    W = np.sqrt(w)[:, None]
    coef = np.linalg.lstsq(X*W, y*np.sqrt(w), rcond=None)[0]
    r = y - X @ coef
    return coef, float(np.sum(w*r*r))


flat = fit([one])
envelope = fit([one, env])
fringe = fit([one, env, fr])
point = fit([one, one, cos_only])
n = len(y)
contrast = float(fringe[0][2]/fringe[0][1]) if abs(fringe[0][1]) > 1e-12 else 0.0
proposals = []
# Chi-square drops larger than 9 per added term count as demanded by the data.
if envelope[1] - fringe[1] > 9 or point[1] < envelope[1] - 9:
    proposals.append(dict(function="cos", multiple=2, length="d", role="term"))
if flat[1] - envelope[1] > 9 and fringe[1] < point[1] - 9:
    proposals.append(dict(function="sinc2", multiple=1, length="a", role="envelope"))
result = dict(observables=dict(chi2_flat=flat[1], chi2_envelope=envelope[1],
                               chi2_envelope_fringes=fringe[1], chi2_point_fringes=point[1],
                               pixels=float(n), fitted_contrast=contrast,
                               offset_adu=float(fringe[0][0])),
              proposals=proposals)
