"""Deterministic objections. Independent of posterior ranking."""
from models import sampling_ok


def audit(design, positions, *, calibration=False, envelope=False, fault=False,
          equivalent=False, concluding=False, guarded=True):
    records = []

    def object_to(key, reason, test, evidence, hard=False):
        records.append(dict(assumption=key, severity="block" if hard else "review",
                            rationale=reason, proposed_test=test, evidence=evidence,
                            disposition="unresolved"))

    a = design.bench
    if not guarded or not sampling_ok(a, design.sensor) or design.protocol.diagnostic:
        object_to("sampling", "Precision admission missing or diagnostic only",
                  "Use finer pixels and repeat admission", design.sensor.pitch_um, True)
    if design.propagation == "far" and a.fresnel_number > .1:
        object_to("far", "Aperture phase error outside budget", "Use Fresnel",
                  a.fresnel_number, True)
    if envelope and max(map(abs, positions), default=0) < .9*a.scale_um2/a.slit_um:
        object_to("width", "Central fringes may hide diffraction",
                  "Include first envelope zero", a.scale_um2/a.slit_um)
    if fault and not calibration:
        object_to("instrument", "Visibility and readout are confounded",
                  "Acquire shutter and pixel calibration", "missing")
    if equivalent:
        object_to("identifiability", "Predictions coincide",
                  "Change geometry or report equivalence", "same spatial marginal")
    blocked = any(r["severity"] == "block" for r in records)
    return dict(role="rule critic", objections=records, executable=not blocked,
                may_conclude=concluding and not records)
