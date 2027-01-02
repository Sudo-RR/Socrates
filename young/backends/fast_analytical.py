"""Paraxial scalar diffraction in micrometres, with linear Jones projections."""
from dataclasses import dataclass
import numpy as np
from models import ApparatusConfig, DetectorModel, Protocol, sampling_ok


@dataclass(frozen=True)
class Design:
    bench: ApparatusConfig
    sensor: DetectorModel
    protocol: Protocol
    tags_deg: tuple = ()
    analyser_deg: float | None = None
    propagation: str = "far"

    def __post_init__(self):
        if self.propagation not in ("far", "fresnel"):
            raise ValueError("unsupported propagation")
        if self.tags_deg and len(self.tags_deg) != self.bench.slits:
            raise ValueError("one tag per slit")
        for angle in (*self.tags_deg, self.analyser_deg):
            if angle is not None and (type(angle) not in (int, float) or not np.isfinite(angle)):
                raise ValueError("angle")


def jones(design):
    # Incident linear polarisation at 45 degrees. Each row is a path.
    fields = np.full((design.bench.slits, 2), 1/np.sqrt(2))
    for i, tag in enumerate(design.tags_deg):
        if tag is not None:
            u = np.array([np.cos(np.radians(tag)), np.sin(np.radians(tag))])
            fields[i] = u * (fields[i] @ u)
    if design.analyser_deg is not None:
        theta = np.radians(design.analyser_deg)
        u = np.array([np.cos(theta), np.sin(theta)])
        fields = np.outer(fields @ u, u)
    return fields


def profile(design, x, visibility, order=64, point=False):
    a = design.bench
    if not 0 <= visibility <= 1 or type(order) is not int or not 2 <= order <= 512:
        raise ValueError("visibility or order")
    x = np.asarray(x, dtype=float)
    if not np.isfinite(x).all() or np.any(abs(x) > 50*a.distance_mm):
        raise ValueError("outside paraxial window")
    centres = (np.arange(a.slits)-(a.slits-1)/2)*a.separation_um
    if design.propagation == "far":
        if a.fresnel_number > .1:
            raise ValueError("far field unresolved")
        amp = np.exp(-2j*np.pi*x[..., None]*centres/a.scale_um2)
        if not point:
            amp *= np.sinc(x[..., None]*a.slit_um/a.scale_um2)
    else:
        if point:
            raise ValueError("point approximation unavailable")
        amp = np.zeros(x.shape+(a.slits,), complex)
        for t in (np.arange(order)+.5)/order-.5:
            y = centres+t*a.slit_um
            amp += np.exp(1j*np.pi*(y*y-2*x[..., None]*y)/a.scale_um2)/order
    fields = jones(design)
    coherent = np.sum(abs(amp @ fields)**2, axis=-1)
    independent = abs(amp)**2 @ np.sum(fields**2, axis=1)
    return (visibility*coherent + (1-visibility)*independent)/a.slits**2


def electrons(design, positions, visibility=1., *, point=False, density=None):
    a, d = design.bench, design.sensor
    if not sampling_ok(a, d) and not design.protocol.diagnostic:
        raise ValueError("undersampled")
    positions = np.asarray(positions, dtype=float)
    if positions.ndim != 1 or not positions.size or np.any(abs(positions)+d.pitch_um/2 > 50*a.distance_mm):
        raise ValueError("pixel window")
    offset = ((np.arange(d.integration_samples)+.5)/d.integration_samples-.5)*d.pitch_um
    x = positions[:, None]+offset
    values = profile(design, x, visibility, point=point) if density is None else density(x)
    if not np.isfinite(values).all() or np.any(values < 0):
        raise ValueError("invalid intensity")
    return design.protocol.exposure_s * (values.mean(axis=1)*a.photons_per_um_s*
                                         d.pitch_um*d.efficiency+d.dark_e_s)


def adc(d, charge):
    return np.clip(np.rint(np.minimum(charge, d.saturation_e)*d.gain_adu_per_e),
                   0, 2**d.bit_depth-1)


class Analytical:
    name = "analytical"

    def predict(self, design, positions, visibility=1., **kwargs):
        return adc(design.sensor, electrons(design, positions, visibility, **kwargs))

    def observe(self, design, positions, visibility, seed):
        return self.predict(design, positions, visibility)
