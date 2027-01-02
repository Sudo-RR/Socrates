"""Candidate theories: named physical hypotheses and a typed symbolic grammar.

Every theory predicts relative intensity as C(θ) @ B(x): a basis of fixed
functions of position and a coefficient per parameter grid point. Parameters
are bounded dimensionless coefficients on a finite grid, so Bayesian fitting
is exact quadrature over that grid. No user code is ever evaluated.
"""
from dataclasses import dataclass, replace
from itertools import product
import numpy as np

from backends.fast_analytical import jones, parts

GRID1 = np.linspace(0, 1, 41)
GRID2 = np.linspace(0, 1, 15)


class Unsupported(ValueError):
    """The theory makes no prediction for this apparatus."""


def _grid(n):
    if n == 0:
        return np.zeros((1, 0))
    axis = GRID1 if n == 1 else GRID2
    return np.array(list(product(axis, repeat=n)))


# ---------------------------------------------------------------- named theories

@dataclass(frozen=True)
class Named:
    """Physical hypotheses, valid for 1-3 slits and linear polarisation tags.

    response: 'ballistic' independent particles with a uniform angular spread;
    'jones' coherent scalar paths with ideal linear Jones projections;
    'blind' polarisation elements attenuate but never mark paths;
    'erase' orthogonal marking destroys coherence irreversibly;
    'photon' single-photon detection events with the Jones intensity as their
    distribution: identical expected counts, a deliberately equivalent rival.
    """
    name: str
    response: str
    envelope: bool = True
    free_visibility: bool = False

    kind = "named"

    @property
    def params(self):
        return ("visibility",) if self.free_visibility and self.response != "ballistic" else ()

    @property
    def grid(self):
        return _grid(len(self.params))

    @property
    def complexity(self):
        return 2 + int(self.envelope) + len(self.params)

    @property
    def formula(self):
        if self.response == "ballistic":
            return "ballistic plateau"
        env = "finite-slit" if self.envelope else "point-slit"
        v = "V" if self.params else "1"
        return f"{env} {self.response} wave, V={v}"

    def klass(self):
        if self.response == "ballistic":
            return dict(fringes=False, envelope=False, response="ballistic", visibility="none")
        return dict(fringes=True, envelope=self.envelope, response=self.response,
                    visibility="free" if self.free_visibility else "unit")

    def supports(self, design):
        return design.propagation == "far"

    def basis(self, design, x):
        """Returns (B with shape (m, *x.shape), C with shape (G, m))."""
        if not self.supports(design):
            raise Unsupported(self.name)
        if self.response == "ballistic":
            through = np.sum(jones(design)**2)/design.bench.slits  # 1 with no polarisers
            return np.full((1,)+np.shape(x), .5*through), np.ones((1, 1))
        coherent, independent = parts(design, x, point=not self.envelope)
        tagged = len(set(design.tags_deg)) > 1
        if self.response == "blind" and tagged:
            coherent, independent = parts(replace(design, tags_deg=()), x,
                                          point=not self.envelope)
        if self.response == "erase" and tagged:
            coherent = independent
        b = np.stack([coherent, independent])  # 'photon' shares the Jones intensity
        v = self.grid[:, 0] if self.params else np.ones(1)
        return b, np.stack([v, 1-v], axis=1)


def public(scenario_theories):
    return [Named(*row) for row in scenario_theories]


# ---------------------------------------------------------------- symbolic grammar
# A factor is (function, integer multiple m, exponent of a, exponent of d, exponent of k).
# Its argument is m * a^ea * d^ed * k^ek with k = π x/(λL) in inverse micrometres.
# Functions need dimensionless arguments: ea + ed - ek = 0, and ek = 1 so each
# factor varies with position. Only even functions are in the grammar, so it
# cannot express a path phase offset: that is a deliberate out-of-grammar case.
FUNCTIONS = ("cos", "sinc2", "gauss")
MAX_TERMS, MAX_FACTORS, MAX_PARAMS = 4, 3, 2


def dimension_error(factor):
    fn, m, ea, ed, ek = factor
    if fn not in FUNCTIONS or type(m) is not int or not 1 <= m <= 4:
        return "symbol"
    if ek != 1:
        return "not position dependent"
    if ea + ed - ek != 0 or ea not in (0, 1) or ed not in (0, 1):
        return "dimension"
    return None


def _apply(fn, z):
    if fn == "cos":
        return np.cos(z)
    if fn == "sinc2":
        return np.sinc(z/np.pi)**2
    return np.exp(-z*z)


@dataclass(frozen=True)
class Symbolic:
    """Sum of terms coef * Π factors. coef is 1 or a free parameter in [0, 1]."""
    terms: tuple  # ((coef, (factor, ...)), ...) with coef 1 or "p"

    kind = "symbolic"

    def __post_init__(self):
        error = validate(self.terms)
        if error:
            raise ValueError(error)

    @property
    def name(self):
        return self.formula

    @property
    def params(self):
        return tuple(f"p{i}" for i in range(sum(c == "p" for c, _ in self.terms)))

    @property
    def grid(self):
        return _grid(len(self.params))

    @property
    def complexity(self):
        return len(self.terms) + sum(len(f) for _, f in self.terms) + len(self.params)

    @property
    def formula(self):
        out, i = [], 0
        for coef, factors in self.terms:
            parts_ = []
            if coef == "p":
                parts_.append(f"p{i}")
                i += 1
            for fn, m, ea, ed, ek in factors:
                arg = "*".join([str(m)] * (m != 1) + ["a"] * ea + ["d"] * ed + ["k"] * ek)
                parts_.append(f"{fn}({arg})")
            out.append("*".join(parts_) or "1")
        return " + ".join(out)

    def klass(self):
        fringes = any(fn == "cos" and ed for _, fs in self.terms for fn, _, _, ed, _ in fs)
        common = set.intersection(*(set(fs) for _, fs in self.terms))
        envelope = any(fn != "cos" and ea for fn, _, ea, _, _ in common)
        if not fringes and not envelope:
            # A position-independent law is the no-interference plateau class.
            return dict(fringes=False, envelope=False, response="ballistic", visibility="none")
        free = any(c == "p" and any(fn == "cos" and ed for fn, _, _, ed, _ in fs)
                   for c, fs in self.terms)
        return dict(fringes=fringes, envelope=envelope, response="jones",
                    visibility=("free" if free else "unit") if fringes else "none")

    def supports(self, design):
        return design.bench.slits == 2 and not design.tags_deg and design.analyser_deg is None

    def basis(self, design, x):
        if not self.supports(design):
            raise Unsupported("two untagged paths only")
        a = design.bench
        k = np.pi*np.asarray(x, float)/a.scale_um2
        rows = []
        for _, factors in self.terms:
            value = np.ones_like(k)
            for fn, m, ea, ed, _ in factors:
                value = value*_apply(fn, m*a.slit_um**ea*a.separation_um**ed*k)
            rows.append(value/len(self.terms))
        g = self.grid
        coef = np.ones((len(g), len(self.terms)))
        j = 0
        for i, (c, _) in enumerate(self.terms):
            if c == "p":
                coef[:, i] = g[:, j]
                j += 1
        return np.stack(rows), coef


def canonical(terms):
    """Sort factors and terms; merge nothing silently (duplicates are invalid)."""
    return tuple(sorted(((c, tuple(sorted(f))) for c, f in terms), key=lambda t: (str(t[0]), t[1])))


def validate(terms):
    if type(terms) is not tuple or not 1 <= len(terms) <= MAX_TERMS:
        return "term count"
    if canonical(terms) != terms:
        return "not canonical"
    if sum(c == "p" for c, _ in terms) > MAX_PARAMS:
        return "too many parameters"
    if not any(c == 1 for c, _ in terms):
        return "no fixed reference term"
    seen = set()
    for c, factors in terms:
        if c not in (1, "p") or type(factors) is not tuple or len(factors) > MAX_FACTORS:
            return "term"
        for f in factors:
            if type(f) is not tuple or len(f) != 5:
                return "factor"
            error = dimension_error(f)
            if error:
                return error
        if factors in seen:
            return "redundant term"
        seen.add(factors)
    return None


def make(terms):
    return Symbolic(canonical(terms))


def from_named(theory):
    """Two-path expression equivalent to a named Jones theory, for seeding."""
    if theory.response == "ballistic":
        return make(((1, ()),))
    env = (("sinc2", 1, 1, 0, 1),) if theory.envelope else ()
    coef = "p" if theory.free_visibility else 1
    return make(((1, env), (coef, env + (("cos", 2, 0, 1, 1),))))


OPERATIONS = ("add-term", "envelope", "drop", "multiple", "free", "function", "rescale")


def random_factor(rng):
    return (rng.choice(FUNCTIONS), rng.randint(1, 4), rng.randint(0, 1), rng.randint(0, 1), 1)


def mutate(expr, op, rng):
    """Returns a new canonical expression or raises ValueError with the reason."""
    terms = [list(t) for t in expr.terms]
    if op == "add-term":
        common = set.intersection(*(set(f) for _, f in expr.terms))
        terms.append(["p", tuple(common) + (random_factor(rng),)])
    elif op == "envelope":
        fn = rng.choice(("sinc2", "gauss"))
        factor = (fn, rng.randint(1, 2), 1, 0, 1)
        terms = [[c, f + (factor,)] for c, f in terms]
    elif op == "drop":
        i = rng.randrange(len(terms))
        if terms[i][1] and rng.random() < .7:
            f = list(terms[i][1])
            f.pop(rng.randrange(len(f)))
            terms[i][1] = tuple(f)
        else:
            terms.pop(i)
    elif op in ("multiple", "function", "rescale"):
        slots = [(i, j) for i, (_, f) in enumerate(terms) for j in range(len(f))]
        if not slots:
            raise ValueError("no factor")
        i, j = rng.choice(slots)
        fn, m, ea, ed, ek = terms[i][1][j]
        if op == "multiple":
            m += rng.choice((-1, 1))
        elif op == "function":
            fn = rng.choice([g for g in FUNCTIONS if g != fn])
        else:
            ea, ed = rng.randint(0, 1), rng.randint(0, 1)
        f = list(terms[i][1])
        f[j] = (fn, m, ea, ed, ek)
        terms[i][1] = tuple(f)
    elif op == "free":
        i = rng.randrange(len(terms))
        terms[i][0] = 1 if terms[i][0] == "p" else "p"
    else:
        raise ValueError("operation")
    return make(tuple((c, tuple(f)) for c, f in terms))


def with_factor(expr, factor, as_envelope):
    """Insert a probe-proposed factor: as a common envelope or as a new term."""
    if as_envelope:
        return make(tuple((c, f + (factor,)) for c, f in expr.terms))
    common = set.intersection(*(set(f) for _, f in expr.terms))
    return make(expr.terms + (("p", tuple(common) + (factor,)),))


def random_expression(rng, attempts=50):
    for _ in range(attempts):
        n = rng.randint(1, 3)
        terms = [(1, tuple(random_factor(rng) for _ in range(rng.randint(0, 2))))]
        terms += [("p", tuple(random_factor(rng) for _ in range(rng.randint(1, 2))))
                  for _ in range(n-1)]
        try:
            return make(tuple(terms))
        except ValueError:
            continue
    return make(((1, ()),))


RESPONSES = ("jones", "blind", "erase", "ballistic")


def label(response, envelope, free):
    if response == "ballistic":
        return "ballistic plateau"
    return f"{'finite' if envelope else 'point'}-slit {response} wave{' (V free)' if free else ''}"


def mutate_named(t, op, rng):
    """Bounded edits of a physical hypothesis; returns a new Named or raises ValueError."""
    response, envelope, free = t.response, t.envelope, t.free_visibility
    if op == "envelope":
        envelope = not envelope
    elif op == "free":
        free = not free
    elif op == "response":
        response = rng.choice([r for r in RESPONSES if r != response])
    else:
        raise ValueError("operation")
    if response == "ballistic":
        envelope, free = False, False
    new = Named(label(response, envelope, free), response, envelope, free)
    if key(new) == key(t):
        raise ValueError("no change")
    return new


def key(theory):
    """Identity of a hypothesis independent of its display name."""
    if theory.kind == "named":
        return ("named", theory.response, theory.envelope and theory.response != "ballistic",
                theory.free_visibility and theory.response != "ballistic")
    return ("symbolic", theory.terms)
