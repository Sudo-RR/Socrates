import unittest
from acceptance import render, vectors
from lab import check


class Acceptance(unittest.TestCase):
    def test_expectations(self):
        for name, design, expected in vectors():
            with self.subTest(name=name):
                try:
                    result = check(design)
                except ValueError:
                    actual = False
                else:
                    actual = result["sampling"] and result["coverage"]
                self.assertEqual(actual, expected)

    def test_emission(self):
        tests = "\n".join(render())
        self.assertEqual(tests.count("#[test]"), 21)
        self.assertEqual(tests.count("plan.operations()"), 3)
        self.assertEqual(tests.count("is_none()"), 18)
