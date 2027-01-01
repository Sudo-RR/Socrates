import unittest
from admission import Profile, Setup, assess


class Admission(unittest.TestCase):
    def test_same_apparatus_different_predictions(self):
        for v in (0, 50, 100):
            for f in (50, 100, 200):
                self.assertEqual(assess(Setup(), Profile(v, f)).status, "admissible")

    def test_witness_and_unknown(self):
        self.assertEqual(assess(Setup(calibrated=False), Profile(pitch_nm=50)).reasons,
                         ("calibration", "units"))
        for bad in (None, True, 1.0):
            self.assertEqual(assess(Setup(wave_nm=bad), Profile()).status, "unresolved")
        self.assertEqual(assess(Setup(), Profile(samples=1)).status, "unresolved")
