import unittest
from mirror_benchmark import evaluate, predict, LIMITS, plan


class Mirror(unittest.TestCase):
    def test_corruption(self):
        traces = {name:dict(samples=[[i/n,predict(i/n,4)[key]] for i in range(n+1)])
                  for name,key,n in zip(("filter","body","mirror","sensor"),LIMITS,(1000,10,10,10))}
        traces["body"]["samples"][-1][0] = sum([.1]*10)
        self.assertTrue(evaluate(traces,4)["passed"])
        traces["sensor"]["samples"][4][1] += .01
        self.assertFalse(evaluate(traces,4)["passed"])
        traces["mirror"]["samples"].pop(4)
        with self.assertRaises(ValueError):
            evaluate(traces,4)

    def test_zero_and_length(self):
        self.assertEqual(predict(1,0)["fraction"],1)
        self.assertAlmostEqual(plan(4,.2)["parameters"]["mirror"]["m_per_K"],2e-6)


if __name__ == "__main__":
    unittest.main()
