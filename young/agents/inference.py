"""Bayesian model comparison with a separate measurement model.

Observation model, per pixel j in ADU (gain G, exposure t):
    y_j = c0_j + A * g_j(θ, b) + δ * h_j + ε_j
g_j   pixel-integrated relative intensity times declared flux, efficiency,
      pitch*b and t*G (zero with the shutter closed);
h_j   t*G, so δ is the undeclared dark-current excess in e/s;
c0_j  t*G times the declared dark current;
ε_j   Gaussian with the shot, read and quantisation variance plus a 1% model
      allowance, evaluated at the observed count (plug-in).
Priors: A ~ N(1, 1) (flux scale), δ ~ N(0, 10^4), binning b ∈ {1, 2, 4} with
a uniform prior, θ uniform on the theory's grid. A and δ are integrated
analytically, θ and b by exact quadrature. A saturated pixel contributes the
censored term log P(Y >= ceiling), evaluated at the flux and dark means fitted to
the unsaturated pixels (a plug-in approximation to the full censored marginal;
the Gaussian tail ignores quantisation at the ceiling).
"""
from math import log, pi, sqrt
import numpy as np

from agents.manifest import CAPABILITIES, design_of
from agents.theories import Unsupported

BINNING = (1, 2, 4)
LOG_BIN_PRIOR = np.log(np.full(3, 1/3))  # no calibration is assumed
A_SD, DARK_SD = 1., 1e4
ALPHA = .01
STRUCTURE_COST = .7  # log prior per unit of complexity


def _log_phi(z):
    """log of the standard normal CDF, stable for large negative z."""
    from math import erfc
    z = np.asarray(z, float)
    out = np.empty_like(z)
    small = z < -5
    out[~small] = np.log(np.maximum(.5*np.vectorize(erfc, otypes=[float])(-z[~small]/sqrt(2)), 1e-300))
    zs = z[small]
    out[small] = -.5*zs*zs - np.log(-zs) - .5*log(2*pi)
    return out


def ceiling(caps=CAPABILITIES):
    d = caps["detector"]
    return min(d["saturation_e"]*d["gain_adu_per_e"], 2**d["bit_depth"]-1)


def noise_sd(mu, caps=CAPABILITIES):
    d = caps["detector"]
    g = d["gain_adu_per_e"]
    mu = np.maximum(mu, 0)
    return np.sqrt(g*mu + (g*d["read_sigma_e"])**2 + 1/12 + (.01*mu)**2)


class Batch:
    def __init__(self, manifest, y, caps=CAPABILITIES):
        self.manifest = manifest
        self.x = np.asarray(manifest["specification"]["positions_um"], float)
        self.y = np.asarray(y, float)
        if self.y.shape != self.x.shape or not np.isfinite(self.y).all():
            raise ValueError("observation shape")
        self.open = manifest["specification"]["shutter"] == "open"
        self.keep = self.y < ceiling(caps) - .5
        d = caps["detector"]
        self.t = manifest["execution"]["exposure_ms"]/1000
        self.h = np.full(self.x.shape, self.t*d["gain_adu_per_e"])
        self.c0 = self.h*d["dark_e_s"]
        self.designs = {b: design_of(manifest, binning=b, caps=caps) for b in BINNING}


def signal_basis(theory, design, x, caps=CAPABILITIES):
    """ADU per unit flux scale for each basis function: shape (m, len(x))."""
    d = design.sensor
    n = d.integration_samples
    offsets = ((np.arange(n)+.5)/n-.5)*d.pitch_um
    try:
        basis, coef = theory.basis(design, np.asarray(x, float)[:, None]+offsets)
    except Unsupported:
        raise
    except ValueError as exc:  # outside the declared approximation domain
        raise Unsupported(str(exc)) from exc
    scale = (design.protocol.exposure_s*design.bench.photons_per_um_s*d.pitch_um*d.efficiency
             * d.gain_adu_per_e)
    return scale*basis.mean(axis=-1), coef


class Fit:
    def __init__(self, theory, batches, cache=None, caps=CAPABILITIES):
        self.theory = theory
        self.caps = caps
        cache = {} if cache is None else cache
        keep = [b.keep for b in batches]
        if not batches:
            self.censored = 0
            self._prior_only()
            return
        y_all = np.concatenate([b.y for b in batches])
        h_all = np.concatenate([b.h for b in batches])
        c0_all = np.concatenate([b.c0 for b in batches])
        free = np.concatenate(keep)
        y, h, c0 = y_all[free], h_all[free], c0_all[free]
        self.censored = int((~free).sum())
        top = ceiling(caps)
        cens_sd = noise_sd(np.array([top]), caps)[0]
        sd = noise_sd(y, caps)
        w = 1/sd**2
        self.n = len(y)
        grid = theory.grid
        logz = np.full((len(BINNING), len(grid)), -np.inf)
        stats = {}
        for i, b in enumerate(BINNING):
            rows, coef = [], None
            try:
                for j, batch in enumerate(batches):
                    key = (theory, id(batch), b)
                    if key not in cache:
                        if batch.open:
                            cache[key] = signal_basis(theory, batch.designs[b], batch.x, caps)
                        else:
                            cache[key] = None
                    value = cache[key]
                    if value is None:
                        rows.append(None)
                    else:
                        rows.append(value[0])
                        coef = value[1]
            except Unsupported:
                continue
            if coef is None:
                coef = np.ones((len(grid), 1))
            m = coef.shape[1]
            basis = np.concatenate([np.zeros((m, len(k))) if r is None else r
                                    for r, k in zip(rows, keep)], axis=1)
            g_all = coef @ basis  # (G, all pixels)
            g, g_cens = g_all[:, free], g_all[:, ~free]
            u = y - c0 - g
            ggg, ggh, ghh = (w*g*g).sum(1), (w*g*h).sum(1), (w*h*h).sum()
            bg, bh, uu = (w*g*u).sum(1), (w*h*u).sum(1), (w*u*u).sum(1)
            s11, s12, s22 = 1/A_SD**2 + ggg, ggh, 1/DARK_SD**2 + ghh
            det = s11*s22 - s12*s12
            quad = (bg*bg*s22 - 2*bg*bh*s12 + bh*bh*s11)/det
            a_mean = 1 + (s22*bg - s12*bh)/det
            dark = (s11*bh - s12*bg)/det
            value = -.5*(uu - quad + np.log(sd**2).sum() + 2*log(A_SD) + 2*log(DARK_SD)
                         + np.log(det) + self.n*log(2*pi))
            # The flux scale is positive: truncate its Gaussian prior at zero.
            z = a_mean/np.sqrt(s22/det)
            value = value + _log_phi(z) - _log_phi(np.array([1/A_SD]))[0]
            if g_cens.shape[1]:
                # Censored pixels: the true count reached the ceiling, P(Y >= c).
                # Plug-in at the flux and dark means fitted to uncensored pixels.
                mu_c = c0_all[~free] + a_mean[:, None]*g_cens + dark[:, None]*h_all[~free]
                value = value + _log_phi(((mu_c - top)/cens_sd).ravel()).reshape(
                    mu_c.shape).sum(1)
            valid = (g_all >= -1e-9).all(1) & np.isfinite(value)
            logz[i] = np.where(valid, value, -np.inf)
            stats[b] = dict(g=g, g_cens=g_cens, a=a_mean, dark=dark, dark_sd=np.sqrt(s11/det))
        self.logz = logz + LOG_BIN_PRIOR[:, None] - log(len(grid))
        self.log_evidence = float(np.logaddexp.reduce(self.logz, axis=None))
        self.supported = np.isfinite(self.log_evidence)
        if not self.supported:
            return
        # Conditional modes per binning, so a binning hypothesis predicts with its own
        # flux scale and dark excess rather than those fitted under another binning.
        self.by_binning = {}
        for ib, b in enumerate(BINNING):
            if b in stats and np.isfinite(self.logz[ib]).any():
                jb = int(np.argmax(self.logz[ib]))
                self.by_binning[b] = (grid[jb], float(stats[b]["a"][jb]),
                                      float(stats[b]["dark"][jb]))
        i, j = np.unravel_index(np.argmax(self.logz), self.logz.shape)
        self.binning, self.theta = BINNING[i], grid[j]
        s = stats[self.binning]
        self.amplitude, self.dark = float(s["a"][j]), float(s["dark"][j])
        self.dark_sd = float(s["dark_sd"][j])
        mu = c0 + self.amplitude*s["g"][j] + self.dark*h
        z = list(abs((y - mu)/sd))
        if self.censored:
            mu_c = c0_all[~free] + self.amplitude*s["g_cens"][j] + self.dark*h_all[~free]
            z += list(np.maximum(0., (top - mu_c)/cens_sd))  # a clipped pixel the fit says is dim
        self.max_z = float(max(z)) if z else 0.
        self.cutoff = sqrt(2*log(2*max(self.n + self.censored, 1)/ALPHA))
        self.adequate = self.max_z <= self.cutoff
        post = np.exp(self.logz - self.log_evidence)
        self.binning_posterior = dict(zip(BINNING, post.sum(1).tolist()))
        self.theta_posterior = post.sum(0)

    def _prior_only(self):
        g = self.theory.grid
        self.n, self.log_evidence, self.supported, self.adequate = 0, 0., True, True
        self.logz = np.tile(LOG_BIN_PRIOR[:, None] - log(len(g)), (1, len(g)))
        self.binning, self.theta = 1, g[len(g)//2]
        self.amplitude, self.dark, self.dark_sd = 1., 0., DARK_SD
        self.max_z, self.cutoff = 0., float("inf")
        self.binning_posterior = dict(zip(BINNING, np.exp(LOG_BIN_PRIOR).tolist()))
        self.by_binning = {}
        self.theta_posterior = np.full(len(g), 1/len(g))

    def conditional_theta(self):
        """Posterior-mode parameters under each binning with posterior >= 0.05."""
        g = self.theory.grid
        out = {}
        for i, b in enumerate(BINNING):
            if self.binning_posterior.get(b, 0) >= .05 and np.isfinite(self.logz[i]).any():
                out[b] = g[int(np.argmax(self.logz[i]))].tolist()
        return out

    def interval(self, index=0, mass=.9):
        """Highest-posterior grid set for one parameter, as [low, high]."""
        grid = self.theory.grid
        if not grid.shape[1]:
            return None
        axis = np.unique(grid[:, index])
        p = np.array([self.theta_posterior[grid[:, index] == v].sum() for v in axis])
        order = np.argsort(-p)
        chosen = order[:np.searchsorted(np.cumsum(p[order]), mass)+1]
        return [float(axis[chosen].min()), float(axis[chosen].max())]

    def predict(self, design, x, binning=None, theta=None):
        """Plug-in predictive mean and noise sd (ADU) at the posterior mode.

        Flux scale and dark excess are fixed at their posterior means; their
        uncertainty is handled by the calibration objection and by the marginal
        likelihood, not here. None if the theory cannot predict this design."""
        from dataclasses import replace
        b = self.binning if binning is None else binning
        theta0, amplitude, dark = self.by_binning.get(b, (self.theta, self.amplitude, self.dark))
        sensor = replace(design.sensor, pitch_um=design.sensor.pitch_um*b)
        try:
            basis, coef = signal_basis(self.theory, replace(design, sensor=sensor), x, self.caps)
        except Unsupported:
            return None
        grid = self.theory.grid
        at = theta0 if theta is None else np.asarray(theta)
        j = int(np.argmin(np.abs(grid - at).sum(1))) if grid.shape[1] else 0
        g = coef[j] @ basis
        d = self.caps["detector"]
        h = design.protocol.exposure_s*d["gain_adu_per_e"]
        mu = h*(d["dark_e_s"] + dark) + amplitude*g
        sat = mu >= .95*ceiling(self.caps)
        return mu, np.where(sat, 1e6, noise_sd(mu, self.caps))


def compare(theories, batches, cache=None, caps=CAPABILITIES):
    fits = [Fit(t, batches, cache, caps) for t in theories]
    prior = np.array([-STRUCTURE_COST*t.complexity for t in theories])
    ev = np.array([f.log_evidence for f in fits]) + prior
    ok = np.isfinite(ev)
    post = np.zeros(len(fits))
    if ok.any():
        post[ok] = np.exp(ev[ok] - np.max(ev[ok]))
        post /= post.sum()
    return fits, post


# ---------------------------------------------------------------- design information

def greedy_information(mu, sd, prior, count, rng, samples=96, allowed=None):
    """Joint expected information I(H; Y_S) in bits for a greedily built set S.

    mu, sd: (K, J) predictive means and sds of K rival hypotheses at J candidate
    pixels. Monte Carlo with common random numbers. Returns (indices, bits)."""
    mu, sd = np.asarray(mu, float), np.asarray(sd, float)
    p = np.asarray(prior, float)
    p = p/p.sum()
    k, j = mu.shape
    if k < 2 or not count:
        return [], 0.
    eps = rng.standard_normal((samples, j))
    y = mu[:, None, :] + sd[:, None, :]*eps[None]  # (K, S, J)
    ll = (-.5*((y[:, :, None, :] - mu[None, None])/sd[None, None])**2
          - np.log(sd[None, None]))  # (K, S, K', J)
    cum = np.zeros((k, samples, k))
    chosen, bits = [], 0.
    mask = np.ones(j, bool) if allowed is None else np.asarray(allowed, bool).copy()
    logp = np.log(np.maximum(p, 1e-300))
    # Once I(H; Y_S) saturates at H(H), keep filling the batch by the expected
    # pairwise separation so extra pixels still sharpen the comparison.
    pair = (p[:, None, None]*p[None, :, None]*((mu[:, None, :]-mu[None, :, :])**2
                                   / (sd[:, None, :]**2+sd[None, :, :]**2))).sum((0, 1))
    pair = pair/(pair.max() + 1e-300)
    for _ in range(min(count, int(mask.sum()))):
        tot = cum[..., None] + ll  # (K, S, K', J)
        own = tot[np.arange(k), :, np.arange(k)]  # (K, S, J)
        mix = np.logaddexp.reduce(logp[None, None, :, None] + tot, axis=2)
        info = ((own - mix).mean(1)*p[:, None]).sum(0)/log(2)
        gain = info - bits + 1e-3*pair
        gain[~mask] = -np.inf
        best = int(np.argmax(gain))
        chosen.append(best)
        bits = max(bits, float(info[best]))
        mask[best] = False
        cum = cum + ll[..., best]
    return chosen, max(bits, 0.)


def separation(mu, sd):
    """Pairwise summed squared standardised differences, (K, K)."""
    d = mu[:, None, :] - mu[None, :, :]
    v = sd[:, None, :]**2 + sd[None, :, :]**2
    return (d*d/v).sum(-1)
