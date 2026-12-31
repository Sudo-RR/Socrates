"""Generate offline Rust integration tests. Never generate production logic."""
import json
from pathlib import Path


def vectors():
    root = Path(__file__).parent / "cases"
    for case in ("near", "edge", "ready", "far"):
        d = json.loads((root / (case + ".json")).read_text())
        yield case, d, case == "ready"
    exact = dict(wave_nm=[500]*2, distance_mm=[200]*2, separation_um=[250]*2,
                 pitch_um=[100]*2, width_um=[2000]*2, slit_um=40, events=1)
    yield "equal", exact, True
    for name, change in [
        ("sampling", dict(wave_nm=[499,500])),
        ("coverage", dict(wave_nm=[500,501])),
        ("zero_pitch", dict(pitch_um=[0,100])),
        ("slit_overlap", dict(slit_um=250)),
        ("partial_pixel", dict(width_um=[2001]*2)),
        ("reverse", dict(distance_mm=[201,200])),
        ("no_events", dict(events=0)),
        ("pitch_hi", dict(pitch_um=[100,101])),
        ("separation_hi", dict(separation_um=[250,251])),
        ("distance_hi", dict(distance_mm=[200,201])),
        ("zero_slit", dict(slit_um=0)),
        ("excess_width", dict(width_um=[2000,1000001])),
        ("zero_distance", dict(distance_mm=[0,200])),
        ("limit", dict(events=1000001)),
        ("u32_max", dict(wave_nm=[4294967295]*2, distance_mm=[4294967295]*2)),
    ]:
        yield name, dict(exact, **change), False
    yield "wide", dict(exact, wave_nm=[100000]*2, distance_mm=[100000]*2,
                       separation_um=[100000]*2, pitch_um=[25000]*2,
                       width_um=[500000]*2, events=1000000), True


def render():
    yield "use young_protocol::{compile, Design, Range, Op};"
    for name, design, accepted in vectors():
        fields = []
        for k, v in design.items():
            value = f"Range {{ lo: {v[0]}, hi: {v[1]} }}" if isinstance(v, list) else str(v)
            fields.append(f"{k}: {value}")
        yield f"#[test] fn case_{name}() {{"
        yield "let d = Design {" + ", ".join(fields) + "};"
        if accepted:
            yield """let plan = compile(d).expect("expected acceptance");
assert_eq!(plan.design(), &d);
assert_eq!(plan.operations(), [
    Op::Source(d.wave_nm),
    Op::Slits(d.slit_um, d.separation_um),
    Op::Detector(d.distance_mm, d.pitch_um, d.width_um),
    Op::Acquire(d.events)
]);"""
        else:
            yield "assert!(compile(d).is_none());"
        yield "}"


if __name__ == "__main__":
    print("\n".join(render()))
    print(Path(__file__).with_name("selection_tests.rs").read_text())
