"""Freeze one offline comparison before accepting a separately sourced histogram."""
import argparse
import hashlib
import json
from pathlib import Path

from discovery import ALPHA, EVENTS, MODELS, ROOT, ROUNDS, gain, proposals, update
from lab import unique

FILES = ["HANDOFF.md", "EXECUTION.md", "ORCHESTRATION.md", "lean-toolchain",
         "lakefile.toml", "young_protocol/EVIDENCE.md", "young_execution/stage2_evidence.md",
         "young_dispatch/EVIDENCE.md"] + [str(p.relative_to(ROOT)) for p in
                                         sorted((ROOT / "theory").glob("*.lean"))]
SOURCES = ["handover.py", "discovery.py", "landscape.py", "proposals.json", "lab.py",
           "young_protocol/examples/profile.rs", "sweep/src/main.rs"] + [
               f"young_{name}/src/lib.rs" for name in ("protocol", "execution", "dispatch")]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(obj):
    return digest(json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode())


def freeze():
    spec = json.loads((ROOT / "proposals.json").read_text(), object_pairs_hook=unique)
    pool = proposals(spec)
    prior = dict.fromkeys(MODELS, 1/len(MODELS))
    gains = {str(i): gain(p["predictions"], prior) for i, p in enumerate(pool) if not p["exclusion"]}
    if not gains:
        raise ValueError("no eligible proposal")
    choice = max(gains, key=gains.get)
    candidate = pool[int(choice)]
    body = dict(schema="young.review/1", physical_authority=False, origin="synthetic predictions",
                proposals=spec, gains_bits=gains, choice=choice, candidate=candidate,
                models=MODELS, prior=prior, events=EVENTS, alpha=ALPHA, look_budget=ROUNDS,
                plan=["Archive this packet and its digest before seeing measurements.",
                      "Independently review safety, calibration and model applicability.",
                      "Use one unseen batch at nominal settings, ordered left to right.",
                      "Check the packet identity, settings and calibration record before scoring.",
                      "Report one survivor, inconclusive, or all rejected. No automatic retry."],
                calibration=["wavelength and geometric metrology", "pixel pitch and origin",
                             "dark counts, linearity and saturation", "alignment and drift"],
                uncertainty="IID categorical detections conditional on total. Nominal geometry only. "
                            "No correction for systematic error, background or quadrature error.",
                rule="discovery.update, one batch with original three-look correction. "
                     "Four regions per model. Reject above sqrt(log(24/alpha)/(2*events)).",
                limits="No hardware commands. Proofs are conditional on return. Host and empirical "
                       "validity unverified. Reports do not include the Rust proof bodies.",
                evidence={f: (ROOT/f).read_text() for f in FILES},
                sha256={f: digest((ROOT/f).read_bytes()) for f in FILES+SOURCES})
    return dict(packet=body, packet_id=identity(body))


def score(packet, observation, expected_id):
    if (packet.get("packet_id") != expected_id or identity(packet["packet"]) != expected_id
            or observation.get("packet_id") != expected_id):
        raise ValueError("packet identity mismatch")
    b = packet["packet"]
    if b["schema"] != "young.review/1" or b["physical_authority"] is not False:
        raise ValueError("unsupported packet")
    for f in SOURCES:
        if b["sha256"][f] != digest((ROOT/f).read_bytes()):
            raise ValueError("review with the frozen source revision")
    if set(observation) != {"packet_id", "origin", "setup", "counts", "source", "calibration"}:
        raise ValueError("unexpected observation fields")
    if observation["origin"] not in ("synthetic", "independent"):
        raise ValueError("unknown origin")
    for k in ("source", "calibration"):
        if not isinstance(observation[k], str) or not observation[k].strip():
            raise ValueError("missing provenance")
    c = b["candidate"]
    if identity(observation["setup"]) != identity(c["setup"]):
        raise ValueError("settings mismatch")
    counts = observation["counts"]
    if not isinstance(counts, list) or any(type(x) is not int or x < 0 for x in counts):
        raise ValueError("bad counts")
    weights, gaps, threshold = update(c["predictions"], b["prior"], counts)
    outcome = ("All rejected" if not weights else next(iter(weights))
               if len(weights) == 1 else "Inconclusive")
    return dict(packet_id=expected_id, observation_id=identity(observation),
                declared_origin=observation["origin"], provenance_verified=False,
                source=observation["source"], calibration=observation["calibration"],
                outcome=outcome, weights=weights, gaps=gaps, threshold=threshold)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--score", nargs=3, metavar=("PACKET", "OBSERVATION", "ARCHIVED_ID"))
    args = cli.parse_args()
    if args.score:
        p, o, pinned = args.score
        result = score(*(json.loads(Path(f).read_text(), object_pairs_hook=unique)
                         for f in (p, o)), pinned)
    else:
        result = freeze()
    print(json.dumps(result, allow_nan=False))
