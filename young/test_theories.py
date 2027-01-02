import random
import unittest
import numpy as np
from agents.manifest import CAPABILITIES, compile_manifest, design_of
from agents.theories import (Named, Symbolic, from_named, make, mutate, mutate_named,
                             random_expression, validate, OPERATIONS)

D = design_of(compile_manifest(CAPABILITIES["reference"], [0]))


class Grammar(unittest.TestCase):
    def test_dimension_typing(self):
        ok = ("cos", 2, 0, 1, 1)
        self.assertIsNone(validate(((1, ()), ("p", (ok,)))))
        for bad, why in [(("cos", 2, 1, 1, 1), "dimension"), (("cos", 2, 0, 0, 0), "not position"),
                         (("sin", 2, 0, 1, 1), "symbol"), (("cos", 9, 0, 1, 1), "symbol")]:
            self.assertIn(why, validate(((1, ()), ("p", (bad,)))) or "")
        self.assertEqual(validate((("p", (ok,)),)), "no fixed reference term")

    def test_named_translation_agrees_on_two_paths(self):
        x = np.linspace(-20000, 20000, 41)
        for env in (True, False):
            n = Named("w", "jones", env, False)
            b1, c1 = n.basis(D, x)
            b2, c2 = from_named(n).basis(D, x)
            np.testing.assert_allclose(c1 @ b1, c2 @ b2, atol=1e-12)

    def test_mutation_creates_new_typed_terms(self):
        rng = random.Random(3)
        seen, rejected = set(), 0
        for _ in range(400):
            try:
                seen.add(mutate(random_expression(rng), rng.choice(OPERATIONS), rng).terms)
            except ValueError:
                rejected += 1
        self.assertGreater(len(seen), 100)
        self.assertGreater(rejected, 0)
        for terms in seen:
            self.assertIsNone(validate(terms))

    def test_canonical_and_even(self):
        a = make(((1, (("cos", 2, 0, 1, 1), ("sinc2", 1, 1, 0, 1))), (1, ())))
        b = make(((1, ()), (1, (("sinc2", 1, 1, 0, 1), ("cos", 2, 0, 1, 1)))))
        self.assertEqual(a, b)
        x = np.array([-5000., 5000.])
        basis, coef = a.basis(D, x)
        v = coef @ basis
        self.assertAlmostEqual(v[0, 0], v[0, 1])

    def test_named_mutation_is_bounded(self):
        rng = random.Random(1)
        t = Named("f", "jones", True, False)
        self.assertTrue(mutate_named(t, "free", rng).free_visibility)
        with self.assertRaises(ValueError):
            mutate_named(t, "teleport", rng)

    def test_polarisation_responses_differ_only_with_marks(self):
        x = np.linspace(-3000, 3000, 9)
        plain = [Named("a", r, True, False).basis(D, x) for r in ("jones", "blind", "erase")]
        for b, c in plain[1:]:
            np.testing.assert_allclose(c @ b, plain[0][1] @ plain[0][0])
        from dataclasses import replace
        marked = replace(D, tags_deg=(0, 90), analyser_deg=45)
        v = [(lambda bc: (bc[1] @ bc[0])[0])(Named("a", r, True, False).basis(marked, x))
             for r in ("jones", "blind", "erase")]
        self.assertGreater(np.ptp(v[0]), .1)
        self.assertGreater(np.ptp(v[0]), 5*np.ptp(v[2]))  # erased: envelope only
