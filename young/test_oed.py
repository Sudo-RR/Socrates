import unittest
from agents.oed_selector import evidence, information, select


class DesignTests(unittest.TestCase):
    def test_information(self):
        self.assertEqual(information([1, 1], [[1, 0], [0, 1]]), 1)
        self.assertEqual(information([1, 1], [[.5, .5]]*2), 0)
        r = select([1, 1], [[10, 20, 20], [10, 50, 50]], 1)
        self.assertEqual(r["ties"], [1, 2])
        self.assertGreater(r["bits"][1], .99)
        self.assertLess(select([1, 1], [[20], [50]], 100)["bits"][0], .1)

    def test_inference(self):
        self.assertEqual(evidence([1, 1], [[0], [1e6]], [1e4], 1)["outcome"], "all rejected")
        self.assertEqual(evidence([1, 1], [[0], [0]], [0], 1)["outcome"], "inconclusive")
        r = evidence([1, 1], [[0], [1e6]], [10], 1, (0, 10))
        self.assertAlmostEqual(sum(r["posterior"]), 1)
        self.assertEqual(r["winner"], 0)
