"""Synthetic model boundaries. No device admission or hardware operations."""
from dataclasses import asdict, dataclass
from math import cos, isfinite, lgamma, log, pi, sin

import investigation as inv


def positive(*values):
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for v in values):
        raise ValueError("expected finite positive quantity")


@dataclass(frozen=True)
class PhysicalHypothesis:
    dynamics: str = "equal-amplitude scalar paths"
    visibility: float = 1.0
    assumptions: tuple = ("monochromatic", "paraxial", "uniform rectangular slits")

    def __post_init__(self):
        if type(self.assumptions) is not tuple or not all(
                type(v) is str and v.strip() for v in self.assumptions):
            raise ValueError("invalid assumptions")
        if (self.dynamics != "equal-amplitude scalar paths"
                or type(self.visibility) not in (int, float) or not 0 <= self.visibility <= 1):
            raise ValueError("unsupported physics")


@dataclass(frozen=True)
class ApparatusConfig:
    wavelength_nm: float
    distance_mm: float
    separation_um: float
    slit_um: float
    photons_per_um_s: float
    slits: int = 2

    def __post_init__(self):
        positive(self.wavelength_nm, self.distance_mm, self.separation_um,
                 self.slit_um, self.photons_per_um_s)
        if type(self.slits) is not int or self.slits not in (1, 2, 3) or self.separation_um <= self.slit_um:
            raise ValueError("invalid aperture")

    @property
    def graph(self):
        return [("source", f"slit-{i}", "detector") for i in range(self.slits)]

    @property
    def scale_um2(self):
        return self.wavelength_nm * self.distance_mm

    @property
    def fresnel_number(self):
        extent = (self.slits - 1) * self.separation_um + self.slit_um
        return extent**2 / self.scale_um2


@dataclass(frozen=True)
class DetectorModel:
    pitch_um: float
    efficiency: float
    gain_adu_per_e: float
    dark_e_s: float
    read_sigma_e: float
    saturation_e: float
    bit_depth: int
    integration_samples: int = 32

    def __post_init__(self):
        positive(self.pitch_um, self.efficiency, self.gain_adu_per_e, self.saturation_e)
        if self.efficiency > 1 or any(type(v) not in (int, float) or not isfinite(v) or v < 0
                                     for v in (self.dark_e_s, self.read_sigma_e)):
            raise ValueError("invalid detector")
        for value, upper in ((self.bit_depth, 32), (self.integration_samples, 4096)):
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError("digitisation or integration")


@dataclass(frozen=True)
class CalibrationPrior:
    """Uniform prior on additive detector dark-current error."""
    low_e_s: float
    high_e_s: float

    def __post_init__(self):
        if not all(type(v) in (int, float) and isfinite(v) for v in
                   (self.low_e_s, self.high_e_s)) or self.low_e_s >= self.high_e_s:
            raise ValueError("empty prior")


@dataclass(frozen=True)
class LiveState:
    calibration_ref: str | None = None
    aligned: bool | None = None

    def __post_init__(self):
        if self.aligned is not None and type(self.aligned) is not bool:
            raise ValueError("alignment")
        if self.calibration_ref is not None and (
                type(self.calibration_ref) is not str or not self.calibration_ref.strip()):
            raise ValueError("calibration reference")


@dataclass(frozen=True)
class Protocol:
    exposure_s: float
    diagnostic: bool = False

    def __post_init__(self):
        positive(self.exposure_s)
        if type(self.diagnostic) is not bool:
            raise ValueError("diagnostic flag")


def intensity(h, a, x_um):
    """Relative intensity, fully coherent on-axis peak normalised to one."""
    u = pi * a.slit_um * x_um / a.scale_um2
    phase = 2 * pi * a.separation_um * x_um / a.scale_um2
    n = a.slits
    cross = sum((n-k) * cos(k * phase) for k in range(1, n))
    return (sin(u)/u if u else 1)**2 * (n + 2*h.visibility*cross) / n**2


def sampling_ok(a, d):
    # Highest spatial frequency includes the finite aperture width.
    extent = (a.slits - 1)*a.separation_um + a.slit_um
    return 4*d.pitch_um*extent < a.scale_um2


def expected_pixel(h, a, d, protocol, x_um):
    """Synthetic pre-readout electron mean. No assertion of calibration."""
    if not isfinite(x_um) or a.fresnel_number > 0.1 or (
            abs(x_um) + d.pitch_um/2 > 0.05*a.distance_mm*1000):
        raise ValueError("Fraunhofer approximation unresolved")
    if not sampling_ok(a, d) and not protocol.diagnostic:
        raise ValueError("undersampled")
    n = d.integration_samples
    mean = sum(intensity(h, a, x_um + d.pitch_um*((i+.5)/n-.5)) for i in range(n))/n
    electrons = protocol.exposure_s * (d.efficiency*a.photons_per_um_s*d.pitch_um*mean + d.dark_e_s)
    return inv.Prediction([electrons], "expected electrons")


def observe(h, a, d, protocol, x_um):
    """Deterministic readout of the mean for detector isolation tests."""
    electrons = expected_pixel(h, a, d, protocol, x_um).values[0]
    adu = min((1 << d.bit_depth)-1, round(min(d.saturation_e, electrons)*d.gain_adu_per_e))
    label = "diagnostic" if protocol.diagnostic else "synthetic"
    return inv.Observation([adu], "ADU", label + " deterministic mean readout")


def log_likelihood(count_e, mean_e):
    """Conditional Poisson log mass before read noise, clipping and ADC."""
    if (type(count_e) is not int or count_e < 0 or type(mean_e) not in (int, float)
            or not isfinite(mean_e) or mean_e < 0):
        raise ValueError("invalid electron count or rate")
    if mean_e == 0:
        return float("-inf") if count_e else 0.
    return count_e*log(mean_e) - mean_e - lgamma(count_e + 1)


def record_design(logbook, h, a, d, protocol, prior, live):
    if d.dark_e_s + prior.low_e_s < 0:
        raise ValueError("negative dark-current support")
    logbook.append("physics", inv.Theory(h.dynamics), origin="declared")
    logbook.append("parameters", inv.ProtocolSpec(dict(visibility=h.visibility)), ["physics"])
    for i, claim in enumerate(h.assumptions):
        logbook.append(f"assumption/{i}", inv.Assumption(claim), ["physics"], origin="declared")
    logbook.append("apparatus", inv.Apparatus(dict(asdict(a), graph=a.graph)))
    logbook.append("detector", inv.Detector(asdict(d)))
    logbook.append("prior", inv.ProtocolSpec(asdict(prior)), ["detector"], origin="declared")
    logbook.append("state", inv.ProtocolSpec(asdict(live)), origin="declared")
    parents = ["parameters", "apparatus", "prior", "state"]
    parents.extend(f"assumption/{i}" for i in range(len(h.assumptions)))
    logbook.append("protocol", inv.ProtocolSpec(asdict(protocol)), parents)
