import unittest
from agents.graph_pruner import catalogue, prune, assess, Element


class Pruner(unittest.TestCase):
    def test_minimal(self):
        for graph in (catalogue(), catalogue()[:-1], catalogue()[::-1]):
            result = prune(graph)
            best = [graph[i] for i in result["optimum"]["ids"]]
            self.assertTrue(assess(best)["feasible"])
            self.assertFalse(assess([e for e in best if e.port != "out"])["feasible"])
            self.assertFalse(any(r["feasible"] and len(r["ids"]) < len(best) for r in result["trials"]))
        self.assertFalse(assess([Element("L", "linear", 0), Element("R", "linear", 90),
                                 Element("out", "linear", 0)])["feasible"])
