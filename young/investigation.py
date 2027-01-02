"""Version 1 investigation journal. No instrument or proof-provider access."""
import hashlib
import json
import platform
import re
from pathlib import Path
from typing import NamedTuple, Protocol

from lab import check, unique

VERSION = "young.investigation/1"


class Theory(NamedTuple):
    equation: str


class Assumption(NamedTuple):
    statement: str


class Consequence(NamedTuple):
    claim: str


class ProofReference(NamedTuple):
    declaration: str
    source: str


class Apparatus(NamedTuple):
    setup: dict


class Detector(NamedTuple):
    settings: dict


class ProtocolSpec(NamedTuple):
    settings: dict


class Proposal(NamedTuple):
    change: dict


class Critique(NamedTuple):
    objection: str
    blocking: bool


class Prediction(NamedTuple):
    values: list
    unit: str


class Observation(NamedTuple):
    values: list
    unit: str
    source: str


class Decision(NamedTuple):
    status: str
    reasons: list


class Posterior(NamedTuple):
    probabilities: dict


class Analysis(NamedTuple):
    method: str
    results: dict


class Assessment(NamedTuple):
    conclusion: str


class Handover(NamedTuple):
    packet: dict
    packet_id: str


class Instrument(Protocol):
    """What an agent may touch: declared capabilities and manifest execution.
    Implemented by agents.instrument.Instrument over benchmarks/world.py."""
    def capabilities(self) -> dict: ...
    def execute(self, manifest: dict) -> dict: ...


class Agent(Protocol):
    """Implemented by agents.scientist.Scientist; journals into a Journal."""
    def run(self) -> dict: ...


SCHEMA = {t.__name__: t for t in (
    Theory, Assumption, Consequence, ProofReference, Apparatus, Detector,
    ProtocolSpec, Proposal, Critique, Prediction, Observation, Decision,
    Posterior, Analysis, Assessment, Handover,
)}


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(record):
    require(type(record) in SCHEMA.values(), "unknown record")
    for key, expected in type(record).__annotations__.items():
        value = getattr(record, key)
        require(type(value) is expected and (expected is not str or value.strip()), key)
    if isinstance(record, (Prediction, Observation)):
        require(record.values and all(type(x) in (int, float) for x in record.values), "values")
    if isinstance(record, Decision):
        require(all(type(x) is str for x in record.reasons), "reasons")
    if isinstance(record, Posterior):
        p = record.probabilities
        require(all(type(k) is str and type(v) in (int, float) and 0 <= v <= 1
                    for k, v in p.items()) and abs(sum(p.values()) - 1) < 1e-10, "posterior")
    if isinstance(record, Handover):
        require(record.packet.get("schema") == "young.review/1"
                and record.packet.get("physical_authority") is False
                and digest(record.packet) == record.packet_id, "frozen packet")


class Journal:
    def __init__(self, commit, seed, versions):
        require(type(commit) is str and re.fullmatch("[0-9a-f]{40}", commit), "commit")
        require(type(seed) is int and type(versions) is dict and versions and
                all(type(k) is str and type(v) is str and v for k, v in versions.items()), "metadata")
        self._header = canonical(dict(schema=VERSION, commit=commit, seed=seed,
                                      versions=versions, physical_authority=False))
        self._events = []
        self._ids = {}
        self._stale = set()

    def append(self, key, record, parents=(), *, replaces=None, origin="simulated"):
        validate(record)
        require(type(key) is str and key and key not in self._ids, "invalid or duplicate ID")
        require(origin in ("formal", "simulated", "measured", "declared"), "origin")
        require(type(parents) in (list, tuple) and all(type(p) is str for p in parents)
                and len(set(parents)) == len(parents), "dependencies")
        require(all(p in self._ids and p not in self._stale for p in parents), "missing or stale")
        kind = type(record).__name__
        stale = set()
        if replaces is not None:
            require(type(replaces) is str and self._ids.get(replaces) == kind
                    and replaces not in self._stale, "invalid revision")
            stale.add(replaces)
            for raw in self._events:
                event = json.loads(raw)
                if stale.intersection(event["parents"]):
                    stale.add(event["id"])
            require(not stale.intersection(parents), "revision depends on superseded inputs")
        event = dict(id=key, kind=kind, data=record._asdict(), parents=list(parents),
                     replaces=replaces, origin=origin, previous=self.head)
        raw = canonical(dict(event, sha256=digest(event)))
        self._events.append(raw)
        self._ids[key] = kind
        self._stale.update(stale)

    @property
    def head(self):
        if self._events:
            return json.loads(self._events[-1])["sha256"]
        return hashlib.sha256(self._header).hexdigest()

    def current(self, key):
        return key in self._ids and key not in self._stale

    def export(self):
        return canonical(dict(header=json.loads(self._header), events=list(map(json.loads, self._events)),
                              head=self.head))


def verify(raw, expected_head):
    """Replay from bytes without importing a simulator. Pin the head out of band."""
    doc = json.loads(raw, object_pairs_hook=unique)
    try:
        header = doc["header"]
        journal = Journal(header["commit"], header["seed"], header["versions"])
        for e in doc["events"]:
            journal.append(e["id"], SCHEMA[e["kind"]](**e["data"]), e["parents"],
                           replaces=e["replaces"], origin=e["origin"])
        require(journal.export() == raw and journal.head == expected_head, "trace mismatch")
        return journal
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid schema") from exc


def import_packet(journal, packet, pin):
    require(packet["packet_id"] == pin, "packet pin")
    journal.append("packet/" + pin, Handover(**packet), origin="declared")


def archive(data, commit):
    require(data["format"] == "young.profiles/1" and data["physical_authority"] is False
            and data["origin"] == "synthetic", "campaign")
    journal = Journal(commit, data["seed"], {"python": platform.python_version(), **data["sha256"]})
    journal.append("campaign", ProtocolSpec({k: v for k, v in data.items() if k != "candidates"}))
    for path in sorted(Path(__file__).with_name("cases").glob("*.json")):
        spec = json.loads(path.read_bytes(), object_pairs_hook=unique)
        check(spec)
        journal.append("case/" + path.stem, ProtocolSpec(spec), origin="declared")
    from admission import Profile, Setup, assess
    for row in data["candidates"]:
        for name, cls in (("setup", Setup), ("profile", Profile)):
            fields = cls.__annotations__
            require(type(row[name]) is dict and row[name].keys() == fields.keys()
                    and all(type(row[name][k]) is t for k, t in fields.items()), name)
        result = assess(Setup(**row["setup"]), Profile(**row["profile"]))
        require(row["decision"]["status"] == result.status
                and tuple(row["decision"]["reasons"]) == result.reasons, "admission mismatch")
        require(type(row["id"]) is int and (row["parent"] is None
                or type(row["parent"]) is int), "candidate ID")
        key = str(row["id"])
        parents = ["campaign"]
        if row["parent"] is not None:
            parents.append(str(row["parent"]) + "/proposal")
        journal.append(key + "/proposal", Proposal({k: row[k] for k in
                       ("id", "parent", "category", "change")}), parents)
        journal.append(key + "/setup", Apparatus(row["setup"]), [key + "/proposal"])
        journal.append(key + "/profile", ProtocolSpec(row["profile"]), [key + "/proposal"])
        decision = row["decision"]
        journal.append(key + "/decision", Decision(decision["status"], list(decision["reasons"])),
                       [key + "/setup", key + "/profile"])
        require((row["prediction"] is not None) == (decision["status"] == "admissible"), "gate")
        if row["prediction"] is not None:
            journal.append(key + "/prediction", Prediction(row["prediction"], "relative pixel mean"),
                           [key + "/decision"])
    return journal


def restore(raw, pin):
    events = json.loads(verify(raw, pin).export())["events"]
    data = {e["id"]: e["data"] for e in events}
    rows = []
    for e in events:
        if e["kind"] == "Proposal":
            key = str(e["data"]["change"]["id"])
            rows.append(dict(e["data"]["change"], setup=data[key + "/setup"]["setup"],
                             profile=data[key + "/profile"]["settings"],
                             decision=data[key + "/decision"],
                             prediction=data.get(key + "/prediction", {}).get("values")))
    return dict(data["campaign"]["settings"], candidates=rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--commit")
    mode.add_argument("--verify")
    args = parser.parse_args()
    if args.commit:
        from landscape import campaign
        log = archive(campaign(42, 12), args.commit)
        with args.file.open("xb") as stream:
            stream.write(log.export())
    else:
        log = verify(args.file.read_bytes(), args.verify)
    print(log.head)
