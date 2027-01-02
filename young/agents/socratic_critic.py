"""Rule-based Socratic critic. Derives objections from evidence, never from flags.

The critic sees the proposed manifest and its Rust verdict, the rival
predictions the agent used, the measurement state and the fits. It returns
structured objections with a machine-actionable proposed test. It cannot
authorise execution: the Rust guard still decides admission independently.
This is a deterministic rule critic, not a language model.
"""
import numpy as np

from agents.inference import ceiling

RESOLVABLE = 16.    # summed squared standardised difference a full scan could reach
UNTESTED = 4.       # below this the selected scan leaves a rival pair untested
EQUIVALENT = 1.     # below this over every searched design: observationally equivalent
PIXEL = .95         # posterior required on one pixel-response (binning) hypothesis


def objection(key, severity, rationale, test, evidence):
    return dict(assumption=key, severity=severity, rationale=rationale, proposed_test=test,
                evidence=evidence, disposition="unresolved")


def audit_design(c):
    """c: dict with verdict, fresnel, names, prior, mu/sd at the selected pixels
    (K, m), dense mu/sd over the design's candidate grid (K, J), dense_x,
    selected_x, searched (K, K) best separation over all searched designs,
    dark_frames, dark_sd_adu, binning_max, binning_sensitivity."""
    out = []
    if not c["verdict"]["admitted"]:
        out.append(objection("admission", "block", "Rust checker rejected the manifest: "
                             + ", ".join(c["verdict"]["reasons"]),
                             dict(action="change-design"), c["verdict"]["reasons"]))
    if c.get("fresnel", 0) > .1:
        out.append(objection("far-field", "block", "Aperture phase outside the far-field budget",
                             dict(action="change-design"), c["fresnel"]))
    top = ceiling()
    if c["mu"].size and float(np.max(c["mu"])) >= .9*top:
        out.append(objection("saturation", "block", "A rival predicts counts near the ADC or "
                             "full-well ceiling; clipped pixels carry no shape information",
                             dict(action="reduce-flux"), float(np.max(c["mu"]))))
    k = len(c["names"])
    p = np.asarray(c["prior"])
    sel = _sep(c["mu"], c["sd"])
    dense = _sep(c["dense_mu"], c["dense_sd"])
    x, span = np.asarray(c["dense_x"]), max(abs(v) for v in c["selected_x"])
    for i in range(k):
        for j in range(i+1, k):
            if min(p[i], p[j]) < .02:
                continue
            if c["searched"][i, j] < EQUIVALENT:
                out.append(dict(objection(
                    "identifiability", "review",
                    f"{c['names'][i]} and {c['names'][j]} predict the same counts within noise "
                    "for every searched admissible design", dict(action="report-equivalence",
                                                                 pair=[i, j]),
                    float(c["searched"][i, j])), names=[c["names"][i], c["names"][j]]))
            elif sel[i, j] < UNTESTED and dense[i, j] >= RESOLVABLE:
                z = (c["dense_mu"][i]-c["dense_mu"][j])**2/(c["dense_sd"][i]**2+c["dense_sd"][j]**2)
                where = float(x[int(np.argmax(z))])
                region = "at wide angles outside the selected span" if abs(where) > span else \
                    "at positions the selection skipped"
                out.append(objection(
                    "untested-rival", "review",
                    f"The scan does not separate {c['names'][i]} from {c['names'][j]}; they "
                    f"diverge most near x = {where:.0f} µm, {region}",
                    dict(action="add-positions", pair=[i, j]), dict(selected=float(sel[i, j]),
                                                                  available=float(dense[i, j]))))
    noise = float(np.median(c["sd"])) if c["sd"].size else 1.
    if not c["dark_frames"] and c["dark_sd_adu"] > .5*noise:
        out.append(objection("dark-calibration", "review", "An unmeasured dark offset can mimic "
                             "reduced visibility or a flat plateau", dict(action="dark-frame"),
                             dict(dark_sd_adu=c["dark_sd_adu"], noise_adu=noise)))
    if c["binning_max"] < PIXEL:
        out.append(objection("pixel-response", "review", "The effective pixel width is not yet "
                             "identified; pixel averaging can mimic reduced coherence and a "
                             "doubled signal can pass for a flux miscalibration",
                             dict(action="discriminate-binning"),
                             dict(max_posterior=c["binning_max"],
                                  visibility_shift=c["binning_sensitivity"])))
    return out


def audit_conclusion(c):
    """c: fits adequacy, posterior, open objections, censored pixels."""
    out = []
    if not c["adequate"]:
        out.append(objection("adequacy", "review", "The leading theory fails the simultaneous "
                             "residual test; no candidate explains the data yet",
                             dict(action="evolve"), c["max_z"]))
    if c["censored"]:
        out.append(objection("saturation", "review", "Saturated pixels were censored from the fit",
                             dict(action="reduce-flux"), c["censored"]))
    return out


def audit_hypotheses(names, predictions, sd):
    """Flag newly generated hypotheses that duplicate an existing one on all data."""
    out = []
    s = _sep(predictions, sd)
    for i in range(len(names)):
        for j in range(i):
            if s[i, j] < 1e-6:
                out.append(objection("redundant-hypothesis", "review",
                                     f"{names[i]} duplicates {names[j]} on every observation",
                                     dict(action="report-equivalence", pair=[j, i]),
                                     float(s[i, j])))
    return out


def _sep(mu, sd):
    mu, sd = np.asarray(mu, float), np.asarray(sd, float)
    if mu.ndim != 2 or not mu.size:
        return np.zeros((len(mu), len(mu)))
    d = mu[:, None, :]-mu[None, :, :]
    return (d*d/(sd[:, None, :]**2+sd[None, :, :]**2)).sum(-1)
