import copy
import json
import shutil
import unittest

from handover import freeze, score, identity


@unittest.skipUnless(shutil.which("cargo"), "requires Cargo")
class Handover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = json.loads(json.dumps(freeze()))
        cls.pin = cls.pack["packet_id"]
        cls.obs = dict(origin="synthetic", packet_id=cls.pin, source="fixture",
                       calibration="simulated", setup=cls.pack["packet"]["candidate"]["setup"],
                       counts=[120]+[0]*299)

    def test_round_trip(self):
        self.assertEqual(self.pin, freeze()["packet_id"])
        self.assertFalse(self.pack["packet"]["physical_authority"])
        result = score(self.pack, self.obs, self.pin)
        self.assertEqual(result["outcome"], "All rejected")
        self.assertEqual(result["declared_origin"], "synthetic")
        self.assertFalse(result["provenance_verified"])

    def test_tampering(self):
        changed = copy.deepcopy(self.pack)
        changed["packet"]["events"] = 121
        changed["packet_id"] = identity(changed["packet"])
        with self.assertRaises(ValueError):
            score(changed, self.obs | dict(packet_id=changed["packet_id"]), self.pin)

    def test_mismatch(self):
        for patch in [dict(origin="unknown"), dict(calibration=""), dict(packet_id="wrong"),
                      dict(setup={}), dict(counts=[120]), dict(counts=[True,119]+[0]*298),
                      dict(counts=[0]*300), dict(counts=[-1,121]+[0]*298)]:
            with self.assertRaises(ValueError):
                score(self.pack, self.obs | patch, self.pin)
