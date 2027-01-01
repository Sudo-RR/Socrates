"""B1 reference checks for a synthetic Young bench. No instrument access."""
from dataclasses import dataclass, fields


@dataclass(frozen=True)
class Setup:
    wave_nm: int = 532
    rail_mm: int = 990
    centres_um: int = 248
    slit_um: int = 40
    pitch_um: int = 50
    width_um: int = 30000
    calibrated: bool = True


@dataclass(frozen=True)
class Profile:
    visibility_pct: int = 100
    frequency_pct: int = 100
    vibration_um: int = 0
    offset_um: int = 0
    samples: int = 32
    pitch_nm: int = 50000


@dataclass(frozen=True)
class Decision:
    status: str
    reasons: tuple[str, ...] = ()


def assess(s: Setup, p: Profile) -> Decision:
    """Trusted caller supplies records. Unknown representations get no prediction."""
    if type(s) is not Setup or type(p) is not Profile:
        return Decision("unresolved", ("record",))
    for record in (s, p):
        for f in fields(record):
            if type(getattr(record, f.name)) is not f.type:
                return Decision("unresolved", (f.name,))
    checks = {
        "wavelength": 400 <= s.wave_nm <= 700,
        "travel": 100 <= s.rail_mm <= 3980,
        "slits": 5 <= s.slit_um <= 90 and s.slit_um < s.centres_um <= 796
                 and s.centres_um >= 100,
        "sensor": s.width_um == 30000 and s.pitch_um in (50, 100, 200),
        "calibration": s.calibrated,
        "visibility": 0 <= p.visibility_pct <= 100,
        "frequency": 50 <= p.frequency_pct <= 200,
        "vibration": 0 <= p.vibration_um <= 100,
        "offset": abs(p.offset_um) <= 500,
        "units": p.pitch_nm == 1000 * s.pitch_um,
    }
    failed = tuple(key for key, ok in checks.items() if not ok)
    if failed:
        return Decision("inadmissible", failed)
    if p.samples not in (16, 32, 64):
        return Decision("unresolved", ("quadrature",))
    return Decision("admissible")
