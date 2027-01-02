"""Declarative Experiment-as-Code manifests and the Rust admission checker.

Agents propose; only young_manifest (Rust) admits. A design is quantised to
integer units here, and the simulated instrument rebuilds the apparatus from
the manifest alone, never from the agent's floating-point proposal.
"""
import atexit
from pathlib import Path
import subprocess
import threading

from backends.fast_analytical import Design
from models import ApparatusConfig, DetectorModel, Protocol

SCHEMA = "young.eac/2"
CRATE = Path(__file__).resolve().parent.parent / "young_manifest"
BINARY = CRATE / "target" / "release" / "young_manifest"

# Public instrument catalogue. Declared values only; faults are not declared.
CAPABILITIES = dict(
    schema="young.capabilities/1",
    bounds=dict(slit_um=(10, 70), separation_um=(100, 650), distance_mm=(450, 3900),
                wavelength_nm=(405, 690), exposure_ms=(1, 25), power=(1, 149)),
    modes=dict(fine=25, standard=100, coarse=200, survey=375, bulk=750),
    slits=(1, 2, 3), angles=(0, 45, 90), divisors=(1, 100),
    detector=dict(efficiency=.8, gain_adu_per_e=1., dark_e_s=10., read_sigma_e=2.,
                  saturation_e=12000., bit_depth=14, integration_samples=32),
    flux_per_power=10.,  # photons per micrometre per second per power unit
    budget_positions=1024, valid_for=100000,
    # Declared aligned reference configuration of the bench (public).
    reference=dict(slits=2, slit_um=40., separation_um=150., wavelength_nm=532.,
                   distance_mm=990., mode="standard", tag=None, analyser=None,
                   exposure_s=.01, power=100.),
    physical_authority=False,
)

BITS = dict(domain=1, geometry=2, far_field=4, sampling=8, window=16, polarisation=32,
            protocol=64, coverage=128)


def compile_manifest(spec, positions_um, *, shutter="open", caps=CAPABILITIES):
    """spec: slits, slit_um, separation_um, wavelength_nm, distance_mm, mode,
    tag, analyser, exposure_s, power. Returns the integer manifest."""
    pitch = caps["modes"].get(spec["mode"])
    if pitch is None:
        raise ValueError("unsupported detector mode")
    positions = [int(round(x)) for x in positions_um]
    if not positions or shutter not in ("open", "closed"):
        raise ValueError("empty scan")
    return dict(
        schema=SCHEMA, physical_authority=False,
        specification=dict(slits=int(spec["slits"]), slit_um=int(round(spec["slit_um"])),
                           separation_um=int(round(spec["separation_um"])),
                           wavelength_nm=int(round(spec["wavelength_nm"])),
                           distance_mm=int(round(spec["distance_mm"])), pitch_um=pitch,
                           tag_deg=spec.get("tag"), analyser_deg=spec.get("analyser"),
                           positions_um=positions, shutter=shutter),
        execution=dict(power=int(round(spec.get("power", 100))), divisor=1,
                       exposure_ms=max(1, int(round(spec["exposure_s"]*1000)))),
        orchestration=dict(batch=len(positions), order="as listed"),
    )


def design_of(manifest, *, binning=1, caps=CAPABILITIES):
    """Apparatus from integer manifest fields only."""
    s, e, d = manifest["specification"], manifest["execution"], caps["detector"]
    flux = caps["flux_per_power"]*e["power"]/e["divisor"]
    bench = ApparatusConfig(float(s["wavelength_nm"]), float(s["distance_mm"]),
                            float(s["separation_um"]), float(s["slit_um"]), flux, s["slits"])
    sensor = DetectorModel(float(s["pitch_um"]*binning), d["efficiency"], d["gain_adu_per_e"],
                           d["dark_e_s"], d["read_sigma_e"], d["saturation_e"], d["bit_depth"],
                           d["integration_samples"])
    tags = () if s["tag_deg"] is None else tuple(s["tag_deg"] if i % 2 else 0
                                                 for i in range(s["slits"]))
    return Design(bench, sensor, Protocol(e["exposure_ms"]/1000), tags, s["analyser_deg"])


def nominal_snapshot(manifest, spent=0, caps=CAPABILITIES):
    """Declared healthy state for pre-screening. The instrument uses its own."""
    e = manifest["execution"]
    return dict(online=1, mounted=1, tuned=1, interlock=1, settled=1, dark=1, remaining=500,
                filter=e["divisor"], wavelength=manifest["specification"]["wavelength_nm"],
                valid_for=caps["valid_for"], spent=spent, budget=caps["budget_positions"])


def line(manifest, snapshot):
    s, e = manifest["specification"], manifest["execution"]
    angle = lambda v: -1 if v is None else v  # noqa: E731
    fields = [s["slits"], s["slit_um"], s["separation_um"], s["wavelength_nm"],
              s["distance_mm"], s["pitch_um"], angle(s["tag_deg"]), angle(s["analyser_deg"]),
              e["exposure_ms"], e["power"], e["divisor"], len(s["positions_um"]),
              max(abs(x) for x in s["positions_um"])]
    fields += [snapshot[k] for k in ("online", "mounted", "tuned", "interlock", "settled",
                                     "dark", "remaining", "filter", "wavelength", "valid_for",
                                     "spent", "budget")]
    if not all(type(v) is int for v in fields):
        raise ValueError("non-integer manifest field")
    return " ".join(map(str, fields))


class GuardUnavailable(RuntimeError):
    pass


class Checker:
    """One persistent Rust process. Any failure is a rejection, never a pass."""

    def __init__(self):
        self._proc = None
        self._lock = threading.Lock()

    def _start(self):
        if not BINARY.exists():
            try:
                subprocess.run(["cargo", "build", "--release", "--locked", "--offline", "--quiet"],
                               cwd=CRATE, check=True, capture_output=True, timeout=600)
            except (OSError, subprocess.SubprocessError) as exc:
                raise GuardUnavailable("young_manifest could not be built") from exc
        self._proc = subprocess.Popen([str(BINARY)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      text=True, bufsize=1)

    def check(self, manifest, snapshot):
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                self._start()
            self._proc.stdin.write(line(manifest, snapshot) + "\n")
            reply = self._proc.stdout.readline().split()
        if len(reply) != 5:
            return dict(admitted=False, reasons=["malformed"], covered=False)
        ok, spec, protocol, execution, batch = map(int, reply)
        reasons = [k for k, bit in BITS.items() if spec & bit]
        if execution:
            reasons.append(f"execution-guard:{execution}")
        if not batch:
            reasons.append("batch-budget")
        return dict(admitted=bool(ok), reasons=reasons, covered=protocol == 1,
                    verified_compiler={0: "rejected", 1: "accepted", 2: "not covered"}[protocol],
                    specification_mask=spec, execution_mask=execution)


    def close(self):
        if self._proc is not None:
            self._proc.stdin.close()
            self._proc.wait(timeout=10)
            self._proc.stdout.close()
            self._proc = None


_shared = Checker()
atexit.register(_shared.close)


def check(manifest, snapshot=None):
    if snapshot is None:
        snapshot = nominal_snapshot(manifest)
    try:
        return _shared.check(manifest, snapshot)
    except (GuardUnavailable, OSError, ValueError) as exc:
        return dict(admitted=False, reasons=[f"guard unavailable: {exc}"], covered=False)
