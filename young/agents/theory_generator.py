"""Dimensionless intensity grammar. No user code or eval."""
from dataclasses import dataclass
from itertools import combinations
import random
import numpy as np
from agents.oed_selector import evidence


@dataclass(frozen=True, order=True)
class Expression:
    envelope: bool
    harmonic: int
    visibility: float

    def __post_init__(self):
        if (type(self.envelope) is not bool or type(self.harmonic) is not int
                or self.harmonic not in (0, 1, 2)
                or type(self.visibility) not in (int, float) or not 0 <= self.visibility <= 1
                or (self.harmonic == 0) != (self.visibility == 0)):
            raise ValueError("invalid term")

    @property
    def formula(self):
        env = "sinc(a*k)^2" if self.envelope else "1"
        term = f"+{self.visibility:g}*cos({self.harmonic*2}*d*k)" if self.harmonic else ""
        return f"{env}*(1{term})/2"

    def evaluate(self, a, x_um):
        if a.slits != 2:
            raise ValueError("two-path grammar")
        k = np.pi*np.asarray(x_um)/a.scale_um2
        env = np.sinc(k*a.slit_um/np.pi)**2 if self.envelope else 1
        return env*(1+self.visibility*np.cos(2*self.harmonic*a.separation_um*k))/2


def mutate(expr, op):
    if op == "envelope":
        return Expression(not expr.envelope, expr.harmonic, expr.visibility)
    if op == "carrier":
        return Expression(expr.envelope, 0, 0.) if expr.harmonic else Expression(expr.envelope, 1, 1.)
    if op == "harmonic" and expr.harmonic:
        return Expression(expr.envelope, 3-expr.harmonic, expr.visibility)
    if op == "contrast" and expr.harmonic:
        return [Expression(expr.envelope, expr.harmonic, i/20) for i in range(1, 20)]
    raise ValueError("missing carrier")


def evolve(initial, predict, y, sigma, seed, rounds=3, baseline="evolve"):
    if baseline not in ("evolve", "random", "fixed"):
        raise ValueError("strategy")
    rng = random.Random(seed)
    pool = set(initial)
    ratings, history = {}, []
    for iteration in range(rounds):
        ranked = sorted(pool, key=lambda e: (-ratings.get(e, 1000), e))
        parents = ranked[:4] if baseline == "evolve" else rng.sample(ranked, min(4, len(ranked)))
        edits = []
        for parent in parents if baseline != "fixed" else []:
            for op in ("carrier", "envelope", "contrast", "harmonic"):
                edit = dict(parent=parent.formula, operation=op)
                edits.append(edit)
                try:
                    new = mutate(parent, op)
                    children = new if type(new) is list else [new]
                    edit["children"] = [e.formula for e in children]
                    pool.update(children)
                except ValueError as exc:
                    edit["rejected"] = str(exc)
        models = sorted(pool)
        # Give each structure a prior mass independent of its grid size.
        groups = [(m.envelope, m.harmonic) for m in models]
        prior = [np.exp(-.3*(int(env)+h))/groups.count((env, h)) for env, h in groups]
        fit = evidence(prior, [predict(m) for m in models], y, sigma)
        for m in models:
            ratings.setdefault(m, 1000.)
        matches = list(combinations(range(len(models)), 2))
        rng.shuffle(matches)
        games = []
        for i, j in matches:
            a, b = models[i], models[j]
            delta = fit["log_likelihood"][i]-fit["log_likelihood"][j]
            result = .5 if abs(delta) < 1e-9 else float(delta > 0)
            update = 16*(result-1/(1+10**((ratings[b]-ratings[a])/400)))
            ratings[a] += update
            ratings[b] -= update
            games.append([i, j, result])
        history.append(dict(round=iteration, edits=edits, formulas=[m.formula for m in models],
                            games=games, elo=[ratings[m] for m in models], evidence=fit))
    return history
