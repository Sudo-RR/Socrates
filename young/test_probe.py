import math
import unittest
from agents.code_explorer import replay, execute


class Probe(unittest.TestCase):
    def test_frequency(self):
        r = replay([math.cos(2*math.pi*5*i/64) for i in range(64)])
        self.assertEqual(r["status"], "ok", r)
        self.assertEqual(r["proposal"]["cycles_per_window"], 5)

    def test_isolation(self):
        for source in ["open('/etc/passwd')", "import socket", "import subprocess",
                       "result = [1]*100000000", "result = 3", "result = [1,2,3]",
                       "for i in range(1000000000): x=i"]:
            self.assertEqual(execute([1, 2, 3, 4], source)["status"], "failed")
