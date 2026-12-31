"""Bounded Bayesian experimental design using final optical readings only."""
import json
import math
import random
import sys

from mirror_benchmark import plan

POOL = tuple(i/4 for i in range(1, 33) if i not in (13, 27))
HOLDOUT = (3.25, 6.75)
FAMILIES = ("stationary", "linear", "quadratic", "cubic")


def generate():
    # Equal mass per law, then uniform mass over its possible amplitudes.
    for exponent, family in enumerate(FAMILIES):
        amplitudes = range(300, 651, 5) if exponent else [0]
        for nm in amplitudes:
            yield dict(law=family, exponent=exponent, nm_at_6V=nm,
                       prior=1/(len(FAMILIES)*len(amplitudes)))


def predict(model, volts):
    motion_nm = model["nm_at_6V"]*(volts/6)**model["exponent"]
    return (1+math.cos(4*math.pi*motion_nm/532))/2


def posterior(scores):
    peak = max(scores)
    weights = [math.exp(s-peak) for s in scores]
    total = math.fsum(weights)
    return [w/total for w in weights]


def moments(weights, values):
    mean = math.fsum(w*v for w,v in zip(weights, values))
    variance = math.fsum(w*(v-mean)**2 for w,v in zip(weights, values))
    return mean, variance


def discover(request, observe):
    if not isinstance(request, dict) or set(request) != {"budget","sigma","seed"}:
        raise ValueError("Expected budget, sigma and seed")
    budget, sigma, seed = (request[k] for k in ("budget","sigma","seed"))
    if (type(budget) is not int or not 1 <= budget <= 12 or
            type(seed) is not int or not 0 <= seed <= 2**32-1 or
            type(sigma) not in (int,float) or not .005 <= sigma <= .5):
        raise ValueError("Use 1–12 training runs, 0.005–0.5 noise and a uint32 seed")
    rng = random.Random(seed)
    models = list(generate())
    scores = [math.log(m["prior"]) for m in models]
    remaining = {v:[predict(m,v) for m in models] for v in POOL}
    history = []

    def measure(volts):
        raw = observe(volts)
        if type(raw) not in (float,int) or not 0 <= raw <= 1:
            raise ValueError("Invalid detector reading")
        return dict(volts=volts, simulated=raw, observed=raw+rng.gauss(0,sigma))

    for _ in range(budget):
        weights = posterior(scores)
        # Predictive variance is a disagreement heuristic, not exact information gain.
        candidates = [dict(volts=v, variance=moments(weights,ys)[1])
                      for v,ys in remaining.items()]
        choice = max(candidates,key=lambda c:c["variance"])
        volts = choice["volts"]
        record = measure(volts)
        predictions = remaining.pop(volts)
        scores = [s-.5*((record["observed"]-y)/sigma)**2 for s,y in zip(scores,predictions)]
        weights = posterior(scores)
        masses = {law:math.fsum(w for w,m in zip(weights,models) if m["law"]==law)
                  for law in FAMILIES}
        history.append(dict(**record, candidates=candidates, posterior=masses,
                            disagreement=choice["variance"]))
        if len(history)>=4 and max(masses.values())>=.99:
            break

    winner = max(masses,key=masses.get)
    # Freeze the leading family's predictions before reading either test point.
    conditional = [w/masses[winner] if m["law"]==winner else 0.
                   for w,m in zip(weights,models)]
    tests = []
    for volts in HOLDOUT:
        mean,var = moments(conditional,[predict(m,volts) for m in models])
        tests.append(dict(volts=volts, predicted=mean, predictive_sd=math.sqrt(var+sigma**2)))
    for test in tests:
        test.update(measure(test["volts"]))
        test["standardized_error"] = abs(test["observed"]-test["predicted"])/test["predictive_sd"]
    confident = len(history)>=4 and masses[winner]>=.99
    consistent = all(t["standardized_error"]<=3 for t in tests)
    verdict = "inconclusive" if not confident else "supported" if consistent else "holdout failed"
    return dict(format="lab.discovery/1", origin="synthetic", verification="unverified",
                request=request, history=history, holdout=tests, leader=winner,
                verdict=verdict, stop="confidence threshold" if confident else "budget",
                models=[dict(**m,posterior=w) for m,w in zip(models,weights)])


def native(request):
    from composition import execute
    runs = []
    def observe(volts):
        design = plan(volts,.1)
        result = execute(design)
        runs.append(dict(plan=design,result=result))
        return result["traces"]["sensor"]["samples"][-1][1]
    report = discover(request, observe)
    report["runs"] = runs
    return report


if __name__ == "__main__":
    print(json.dumps(native(json.load(sys.stdin)),allow_nan=False))
