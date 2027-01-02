"""Evaluation-side simulator. Return only ADC arrays to the inference process."""
from dataclasses import dataclass, replace
import numpy as np
from backends.fast_analytical import Analytical, adc, electrons


@dataclass(frozen=True)
class Fault:
    dark_e_s: float = 0.
    binning: int = 1
    drift_ppm: float = 0.
    stray_e_s: float = 0.

    def __post_init__(self):
        if self.binning not in (1, 2, 4) or type(self.binning) is not int:
            raise ValueError("binning")
        if not all(np.isfinite(x) and x >= 0 for x in
                   (self.dark_e_s, self.drift_ppm, self.stray_e_s)):
            raise ValueError("fault")


class Realistic(Analytical):
    name = "shot-read"

    def __init__(self, fault=Fault(), noise=True):
        self._fault = fault
        self._noise = noise

    def observe(self, design, positions, visibility, seed):
        rng = np.random.default_rng(seed)
        f = self._fault
        d, a = design.sensor, design.bench
        sensor = replace(d, pitch_um=d.pitch_um*f.binning,
                         dark_e_s=d.dark_e_s + f.dark_e_s + f.stray_e_s)
        bench = replace(a, distance_mm=a.distance_mm*(1+rng.normal()*f.drift_ppm*1e-6))
        actual = replace(design, bench=bench, sensor=sensor)
        mean = electrons(actual, positions, visibility)
        if self._noise:
            mean = rng.poisson(mean) + rng.normal(0, d.read_sigma_e, mean.shape)
        return adc(sensor, mean)
