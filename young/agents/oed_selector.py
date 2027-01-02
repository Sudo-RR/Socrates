"""Discrete, censored Gaussian approximation to a single ADU observation."""
from math import erf, sqrt
import numpy as np


def normalise(weights):
    p = np.asarray(weights, float)
    if p.ndim != 1 or not np.isfinite(p).all() or np.any(p < 0) or p.sum() <= 0:
        raise ValueError("prior")
    return p / p.sum()


def information(prior, likelihood):
    p = normalise(prior)
    q = np.asarray(likelihood, float)
    if q.ndim != 2 or q.shape[0] != len(p) or np.any(q < 0) or not np.allclose(q.sum(1), 1):
        raise ValueError("conditional probabilities")
    mix = p @ q
    ratio = np.divide(q, mix, out=np.ones_like(q), where=(q > 0) & (mix > 0))
    return max(0., float(np.sum(p[:, None]*q*np.log2(ratio))))


def conditional(means, sigma, offsets, ceiling):
    """Rows are H, columns are adaptive detector bins, averaged over offsets."""
    mu = np.asarray(means, float)
    noise = np.broadcast_to(sigma, mu.shape)
    if (not np.isfinite(mu).all() or not np.isfinite(noise).all() or
            np.any(noise <= 0) or not len(offsets) or not ceiling > 0):
        raise ValueError("response")
    centres = mu[:, None]+np.asarray(offsets)
    edges = np.unique(np.clip((centres[:, :, None] + noise[:, None, None]*
                               np.array([-2., -1., 0., 1., 2.])).ravel(), .5, ceiling-.5))
    edges = np.unique(np.concatenate([edges, (edges[1:]+edges[:-1])/2]))
    z = (edges-centres[..., None])/(sqrt(2)*noise[:, None, None])
    cdf = (.5+.5*np.vectorize(erf)(z)).mean(axis=1)
    return np.diff(cdf, axis=1, prepend=0., append=1.)


def select(prior, predictions, sigma, offsets=(0.,), ceiling=16383, cost=1.):
    means = np.asarray(predictions, float)
    if means.ndim != 2 or not np.isfinite(cost) or cost <= 0:
        raise ValueError("design")
    scale = np.broadcast_to(sigma, means.shape)
    bits = [information(prior, conditional(m, s, offsets, ceiling))
            for m, s in zip(means.T, scale.T)]
    ties = np.flatnonzero(np.isclose(bits, max(bits), rtol=1e-9, atol=1e-12)).tolist()
    return dict(index=ties[0], ties=ties, bits=bits, utility=max(bits)/cost)


def evidence(prior, predictions, observation, sigma, offsets=(0.,), alpha=.01):
    """Independent Gaussian pixels conditional on one common baseline offset."""
    p = normalise(prior)
    mu, y = np.asarray(predictions, float), np.asarray(observation, float)
    s = np.broadcast_to(sigma, mu.shape)
    if (mu.shape != (len(p), y.size) or y.ndim != 1 or not y.size or not len(offsets)
            or not 0 < alpha < 1 or not np.isfinite(mu).all() or not np.isfinite(y).all()
            or not np.isfinite(s).all() or np.any(s <= 0) or not np.isfinite(offsets).all()):
        raise ValueError("measurement")
    z = (y-mu[:, None, :]-np.asarray(offsets)[None, :, None])/s[:, None, :]
    ll = (-.5*z*z-np.log(s[:, None, :]*sqrt(2*np.pi))).sum(axis=2)
    log_l = np.logaddexp.reduce(ll, axis=1)-np.log(len(offsets))
    with np.errstate(divide="ignore"):
        joint = np.log(p)+log_l
    posterior = np.exp(joint-np.max(joint))
    posterior /= posterior.sum()
    # Union bound over pixels via Gaussian tail. Require rejection at every offset.
    cutoff = sqrt(2*np.log(2*y.size/alpha))
    adequate = (np.max(abs(z), axis=2).min(axis=1) <= cutoff)
    best = int(np.argmax(posterior))
    outcome = ("all rejected" if not adequate.any() else
               "supported" if adequate[best] and posterior[best] >= .95 else "inconclusive")
    return dict(log_likelihood=log_l.tolist(), posterior=posterior.tolist(),
                adequate=adequate.tolist(), outcome=outcome,
                winner=best if outcome == "supported" else None)
