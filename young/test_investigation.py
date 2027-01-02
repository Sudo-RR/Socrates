import json
from pathlib import Path
import shutil
import unittest

from investigation import (Apparatus, Journal, Posterior, Prediction, archive,
                           canonical, import_packet, restore, verify)
from landscape import campaign


class Investigation(unittest.TestCase):
    def setUp(self):
        self.log = Journal("a"*40, 42, {"python": "3"})

    def test_roundtrip(self):
        data = campaign(42, 12)
        log = archive(data, "a"*40)
        raw = log.export()
        self.assertEqual(raw, archive(data, "a"*40).export())
        self.assertEqual(canonical(data), canonical(restore(raw, log.head)))
        events = {e["id"]: e for e in json.loads(raw)["events"]}
        for path in Path(__file__).with_name("cases").glob("*.json"):
            self.assertEqual(json.loads(path.read_bytes()), events["case/"+path.stem]["data"]["settings"])

    def test_revision(self):
        log = archive(campaign(1, 0), "b"*40)
        raw, pin = log.export(), log.head
        log.append("revised", Apparatus({"rail_mm": 1000}), replaces="0/setup")
        self.assertFalse(verify(log.export(), log.head).current("0/prediction"))
        self.assertTrue(log.current("1/prediction"))
        self.assertTrue(verify(raw, pin).current("0/prediction"))
        with self.assertRaises(ValueError):
            log.append("bad", Prediction([1], "relative"), ["0/decision"])

    def test_atomic_rejection(self):
        log = self.log
        record = Apparatus({"rail_mm": 990})
        log.append("a", record)
        before = log.export()
        record.setup.clear()
        for key, item, parents in [
            ("a", record, []), ("b", record, ["b"]), ("b", record, ["missing"]),
            ("b", Prediction([float("inf")], "x"), []), ("b", Prediction([True], "x"), []),
            ("b", Posterior({"a": 0.8}), []), ("b", Prediction([float("nan")], "x"), []),
        ]:
            with self.assertRaises(ValueError):
                log.append(key, item, parents)
        self.assertEqual(log.export(), before)

    def test_integrity(self):
        self.log.append("a", Apparatus({"rail_mm": 990}))
        raw, pin = self.log.export(), self.log.head
        for bad in [raw.replace(b'990', b'991'), raw.replace(b'/1', b'/2'),
                    raw.replace(b'990', b'990,"rail_mm":990'), raw.replace(b'[]', b'["a"]')]:
            with self.assertRaises(ValueError):
                verify(bad, pin)
        with self.assertRaises(ValueError):
            verify(raw, "0"*64)

    @unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
    def test_packet(self):
        from handover import freeze
        packet = freeze()
        pin = packet["packet_id"]
        import_packet(self.log, packet, pin)
        raw = verify(self.log.export(), self.log.head).export()
        self.assertEqual(canonical(json.loads(raw)["events"][0]["data"]), canonical(packet))
        packet["packet"]["events"] += 1
        with self.assertRaises(ValueError):
            import_packet(Journal("a"*40, 42, {"python": "3"}), packet, pin)
