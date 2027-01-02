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


class Relaxation(unittest.TestCase):
    def test_pruning_from_over_complete_graphs(self):
        from agents.graph_pruner import random_catalogue, relax
        feasible = 0
        for seed in range(4):
            graph = random_catalogue(seed)
            r = relax(graph, seed)
            self.assertEqual(r["trace"][0]["size"], len(graph))
            for step in r["trace"][1:]:
                self.assertIn("accepted", step)
            if r["feasible"]:
                feasible += 1
                final = [Element(**e) for e in r["final"]]
                self.assertTrue(assess(final)["feasible"])
                self.assertLess(len(final), len(graph))
                self.assertIn("analyser", r["diagram"])
                # Minimality only relative to the exhaustive search of this catalogue.
                if len(graph) <= 14:
                    self.assertGreaterEqual(len(final), len(prune(graph)["optimum"]["ids"]))
        self.assertGreaterEqual(feasible, 3)
