import unittest
from dataclasses import replace
from agents.search import design, search
from agents.socratic_critic import audit


class Critic(unittest.TestCase):
    def test_revision(self):
        b = design(search(1, 1)["best"]["specification"])
        flags = dict(envelope=True, fault=True, concluding=True)
        result = audit(b, [0], **flags)
        self.assertEqual([r["assumption"] for r in result["objections"]], ["width", "instrument"])
        self.assertFalse(result["may_conclude"])
        self.assertTrue(audit(b, [35000], calibration=True, **flags)["may_conclude"])
        self.assertFalse(audit(b, [0], equivalent=True, concluding=True)["may_conclude"])
        coarse = replace(b, sensor=replace(b.sensor, pitch_um=2000))
        self.assertFalse(audit(coarse, [0])["executable"])
        self.assertFalse(audit(b, [0], guarded=False)["executable"])
