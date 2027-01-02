"""The closed discovery loop.

    generate / revise hypotheses -> critic audits hypotheses
    -> hybrid design search scored by joint expected information
    -> critic audits the experiment -> revise or stop
    -> compile manifest -> Rust guard (here as pre-screen, again in the instrument)
    -> instrument returns ADU only -> probe writes and runs analysis code
    -> Bayesian update and adequacy -> repeat or stop by a predeclared rule.

The agent holds an Instrument handle and public theories, never the truth.
Every action, including rejected candidates and objections, is journalled.
"""
from dataclasses import asdict
import random
import time

import numpy as np

from agents import code_explorer, socratic_critic as critic
from agents.inference import Batch, ceiling, compare, greedy_information
from agents.manifest import check, compile_manifest, design_of
from agents.search import BOUNDS, candidate_positions, search
from agents.theories import (OPERATIONS, Symbolic, from_named, key, make, mutate,
                             mutate_named, random_expression, with_factor)
import investigation as inv

THRESHOLD = .95        # posterior for a conclusion
PRECISION = .2         # widest 90% parameter interval accepted before the budget ends
TOP = 4                # rival hypotheses considered for design
POPULATION = 12        # generated hypotheses kept in addition to public ones

DEFAULTS = dict(critic=True, evolve=True, design="information", batches=8, positions=12,
                search_budget=48, live=False, start=None)


def plain(value):
    """JSON-safe copy: numpy scalars and arrays to Python, tuples to lists."""
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return plain(value.tolist())
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def _pick(fits, post, k=TOP):
    order = [i for i in np.argsort(-post, kind="stable") if fits[i].supported and post[i] > 1e-4]
    return order[:k]


class Scientist:
    def __init__(self, instrument, public, seed, journal, prefix="", **config):
        self.prefix = prefix
        self.instrument = instrument
        self.caps = instrument.capabilities()
        self.config = dict(DEFAULTS, **config)
        self.seed = seed
        self.rng = random.Random(seed)
        self.nprng = np.random.default_rng(seed)
        self.journal = journal
        self.public = list(public)
        self.population = list(public)
        self.rng.shuffle(self.population)  # no ordering advantage
        self.ids, self.events = {}, []
        for t in self.population:
            self._record_theory(t, [], "initial")
        self.batches, self.cache = [], {}
        self.elo = {key(t): 1000. for t in self.population}
        self.ledger = []        # every objection ever raised
        self.open = {}          # unresolved objections by (assumption, pair)
        self.incumbent = None
        self.rejections = 0
        self.inadequate_rounds = 0
        self.observations = 0
        self.cost = 0.

    # ------------------------------------------------------------ journal helpers
    def _append(self, kind, record, parents=(), origin="simulated"):
        name = f"{self.prefix}{kind}/{len(self.events)}"
        if isinstance(record, (inv.Analysis, inv.Proposal)):
            record = type(record)(*[plain(v) for v in record])
        self.journal.append(name, record, [p for p in parents if p], origin=origin)
        self.events.append(name)
        return name

    def _record_theory(self, theory, parents, how):
        k = key(theory)
        if k in self.ids:
            return
        self.ids[k] = self._append("theory", inv.Theory(theory.formula),
                                   [self.ids[key(p)] for p in parents], origin="declared")
        self._append("note", inv.Analysis("theory origin", dict(theory=theory.formula, how=how,
                                                                kind=theory.kind)),
                     [self.ids[k]], origin="declared")

    # ------------------------------------------------------------ hypotheses
    def _fit(self):
        fits, post = compare(self.population, self.batches, self.cache, self.caps)
        return fits, post

    def _tournament(self, fits):
        """Pairwise Elo on log evidence. Guides which parents are mutated only."""
        idx = [i for i, f in enumerate(fits) if f.supported]
        games = []
        pairs = [(i, j) for a, i in enumerate(idx) for j in idx[a+1:]]
        self.rng.shuffle(pairs)
        for i, j in pairs:
            a, b = key(self.population[i]), key(self.population[j])
            delta = fits[i].log_evidence - fits[j].log_evidence
            result = .5 if abs(delta) < 1e-9 else float(delta > 0)
            expect = 1/(1+10**((self.elo[b]-self.elo[a])/400))
            self.elo[a] += 16*(result-expect)
            self.elo[b] -= 16*(result-expect)
            games.append([self.population[i].formula, self.population[j].formula, result])
        return games

    def _evolve(self, fits, post, probe_proposals):
        if not self.config["evolve"] or not self.batches:
            return []
        games = self._tournament(fits)
        ranked = sorted(range(len(self.population)),
                        key=lambda i: -self.elo[key(self.population[i])])
        parents = [self.population[i] for i in ranked[:4] if fits[i].supported]
        children, edits = [], []
        if len(self.batches) == 1 or not self.rng.randrange(3):
            # Fresh random structures keep the population from collapsing onto its seeds.
            for _ in range(3):
                children.append((random_expression(self.rng), None, "random"))
        two_path = all(b.designs[1].bench.slits == 2 and not b.designs[1].tags_deg
                       and b.designs[1].analyser_deg is None for b in self.batches if b.open)
        for parent in parents:
            ops = (self.rng.sample(OPERATIONS, 3) if parent.kind == "symbolic"
                   else ["envelope", "free", "response"])
            for op in ops:
                edit = dict(parent=parent.formula, operation=op)
                try:
                    child = (mutate(parent, op, self.rng) if parent.kind == "symbolic"
                             else mutate_named(parent, op, self.rng))
                    children.append((child, parent, op))
                    edit["child"] = child.formula
                except ValueError as exc:
                    edit["rejected"] = str(exc)
                edits.append(edit)
            if parent.kind == "named" and two_path and parent.response != "ballistic":
                try:
                    children.append((from_named(parent), parent, "translate"))
                except ValueError:
                    pass
        symbolic = [p for p in parents if p.kind == "symbolic"][:2] or \
            [from_named(p) for p in parents if p.kind == "named" and p.response != "ballistic"][:1]
        for proposal in probe_proposals:
            factor = (proposal["function"], proposal["multiple"],
                      int(proposal["length"] == "a"), int(proposal["length"] == "d"), 1)
            for parent in symbolic:
                edit = dict(parent=parent.formula, operation="probe", proposal=proposal)
                try:
                    child = with_factor(parent, factor, proposal["role"] == "envelope")
                    children.append((child, parent, "probe"))
                    edit["child"] = child.formula
                except ValueError as exc:
                    edit["rejected"] = str(exc)
                edits.append(edit)
        known = {key(t) for t in self.population}
        added = []
        for child, parent, op in children:
            if key(child) in known:
                continue
            known.add(key(child))
            if parent is not None and key(parent) not in self.ids:
                self._record_theory(parent, [], "seed")
            self._record_theory(child, [parent] if parent is not None else [], op)
            self.population.append(child)
            self.elo.setdefault(key(child), 1000. if parent is None else self.elo.get(key(parent), 1000.))
            added.append(child.formula)
        fits, post = self._fit()
        # Keep public theories and the best generated ones; report what was dropped.
        public = {key(t) for t in self.public}
        generated = [i for i in np.argsort(-post, kind="stable")
                     if key(self.population[i]) not in public]
        keep = set(generated[:POPULATION]) | {i for i, t in enumerate(self.population)
                                              if key(t) in public}
        dropped = [self.population[i].formula for i in range(len(self.population))
                   if i not in keep]
        self.population = [t for i, t in enumerate(self.population) if i in keep]
        self._append("evolution", inv.Analysis("mutation and Elo tournament", dict(
            edits=edits, added=added, dropped=dropped, games=games,
            elo={t.formula: round(self.elo[key(t)], 2) for t in self.population})),
            [self.events[-1]])
        return added

    # ------------------------------------------------------------ design
    def _predictions(self, fits, rivals, design, x, binnings=None, thetas=None):
        out = []
        for i in rivals:
            for b in binnings or [None]:
              for th in thetas if thetas is not None else [None]:
                p = fits[i].predict(design, x, b, th)
                if p is None:
                    return None
                out.append(p)
        mu = np.array([p[0] for p in out])
        sd = np.array([p[1] for p in out])
        return mu, sd

    def _score(self, fits, rivals, prior, store, binnings=None, thetas=None):
        m = self.config["positions"]
        method = self.config["design"]

        def score(spec, manifest):
            from agents.theories import Unsupported
            design = design_of(manifest, caps=self.caps)
            x = np.asarray(manifest["specification"]["positions_um"], float)
            pred = self._predictions(fits, rivals, design, x, binnings, thetas)
            if pred is None:
                raise Unsupported("a rival cannot predict this apparatus")
            mu, sd = pred
            if mu.ndim != 2 or not len(mu):
                raise Unsupported("no rival to compare")
            p = prior
            if method == "rms" and len(mu) >= 2:
                z = np.abs(mu[0]-mu[1])/np.sqrt(sd[0]**2+sd[1]**2)
                chosen = np.argsort(-z, kind="stable")[:m].tolist()
                bits = float(np.sqrt(np.mean(z**2)))
            elif method == "random":
                chosen = sorted(self.nprng.choice(len(x), m, replace=False).tolist())
                bits = 1.
            else:
                chosen, bits = greedy_information(mu, sd, p, m, self.nprng)
            if binnings is None and thetas is None and len(mu) >= 2:
                dense = critic._sep(mu, sd)
                best = store.setdefault("searched", np.zeros_like(dense))
                np.maximum(best, dense, out=best)
            store.setdefault("predictions", {})[id(manifest)] = (mu, sd, x)
            return dict(bits=bits, selected=sorted(chosen))
        return score

    def _plan(self, fits, post, target=None, budget=None):
        """Search designs. target: None (theories), ("binning", leader), ("theta", leader)."""
        rivals = _pick(fits, post)
        binnings = thetas = None
        if target and target[0] == "binning":
            rivals, binnings = [target[1]], [1, 2, 4]
            prior = np.array([fits[target[1]].binning_posterior[b] for b in binnings])
        elif target and target[0] == "theta":
            f = fits[target[1]]
            rivals = [target[1]]
            grid, w = f.theory.grid, f.theta_posterior
            thetas = grid[np.argsort(-w, kind="stable")[:6]]
            prior = np.array([w[int(np.argmin(np.abs(grid-t).sum(1)))] for t in thetas])
        elif target and target[0] == "pair":
            rivals, prior = list(target[1:]), np.array([.5, .5])
        else:
            prior = post[rivals]/post[rivals].sum() if rivals else np.ones(0)
        store = {}
        strategy = "random" if self.config["design"] == "random" else "hybrid"
        result = search(self.rng.randrange(1 << 30), budget or self.config["search_budget"],
                        self._score(fits, rivals, prior, store, binnings, thetas), strategy,
                        start=self.incumbent or self.caps.get("reference"),
                        anchors=[self.caps["reference"]] if self.caps.get("reference") else [])
        rows = result["evaluations"]
        eligible = [r for r in rows if r["status"] == "eligible"]
        if self.config["design"] == "random" and eligible:
            choice = self.rng.choice(eligible)
        else:
            choice = result["best"]
        self._append("search", inv.Analysis("design search", dict(
            strategy=strategy, objective=self.config["design"],
            target=None if target is None else [str(t) for t in target],
            rivals=[self.population[i].formula for i in rivals],
            candidates=[dict(specification=r["specification"], status=r["status"],
                             reason=r.get("reason"), bits=r.get("bits"), cost=r.get("cost"),
                             utility=r.get("utility")) for r in rows])),
            [self.events[-1]])
        self.rejections += sum(r["status"] in ("invalid", "approximation-inapplicable")
                               for r in rows)
        return choice, rivals, prior, store

    # ------------------------------------------------------------ one experiment
    def _audit(self, fits, post, rivals, manifest, verdict, store):
        if not self.config["critic"]:
            return []
        design = design_of(manifest, caps=self.caps)
        x = np.asarray(manifest["specification"]["positions_um"], float)
        pred = self._predictions(fits, rivals, design, x)
        dense_x = np.asarray(candidate_positions(self._spec_of(manifest)), float)
        dense = self._predictions(fits, rivals, design, dense_x)
        if pred is None or dense is None:
            return []
        leader = fits[rivals[0]]
        cond = leader.conditional_theta()
        shift = 0.
        if len(cond) > 1 and leader.theory.grid.shape[1]:
            values = np.array(list(cond.values()))
            shift = float(np.max(values.max(0)-values.min(0)))
        searched = store.get("searched")
        if searched is None or searched.shape != (len(rivals),)*2:
            searched = np.full((len(rivals),)*2, np.inf)  # not measured for this rival set
        return critic.audit_design(dict(
            verdict=verdict, fresnel=design.bench.fresnel_number,
            names=[self.population[i].formula for i in rivals], prior=post[rivals],
            mu=pred[0], sd=pred[1], dense_mu=dense[0], dense_sd=dense[1], dense_x=dense_x,
            selected_x=x, searched=searched,
            dark_frames=any(not b.open for b in self.batches),
            dark_sd_adu=design.protocol.exposure_s*self.caps["detector"]["gain_adu_per_e"]
            * leader.dark_sd,
            binning_max=max(leader.binning_posterior.values()), binning_sensitivity=shift))

    def _spec_of(self, manifest):
        s, e = manifest["specification"], manifest["execution"]
        mode = next(k for k, v in self.caps["modes"].items() if v == s["pitch_um"])
        return dict(slits=s["slits"], slit_um=s["slit_um"], separation_um=s["separation_um"],
                    wavelength_nm=s["wavelength_nm"], distance_mm=s["distance_mm"], mode=mode,
                    tag=s["tag_deg"], analyser=s["analyser_deg"],
                    exposure_s=e["exposure_ms"]/1000, power=e["power"])

    def _execute(self, manifest, parents, label):
        verdict = check(manifest)
        status = f"admitted ({verdict['assurance']})" if verdict["admitted"] else "rejected"
        guard = self._append("guard", inv.Decision(status, verdict["reasons"]), parents)
        if not verdict["admitted"]:
            return None, guard
        reply = self.instrument.execute(manifest)
        if reply.get("status") != "ok":
            self._append("refusal", inv.Decision("refused by instrument",
                                                 list(map(str, reply.get("reasons", [])))), [guard])
            return None, guard
        batch = Batch(manifest, reply["adu"], self.caps)
        self.batches.append(batch)
        self.observations += len(batch.y)
        spec = self._spec_of(manifest)
        self.cost += 1 + 100*spec["exposure_s"]
        obs = self._append("observation", inv.Observation(
            [float(v) for v in batch.y], "ADU",
            f"synthetic instrument, {label}, {reply.get('assurance', 'unknown')}"),
                           [guard])
        return batch, obs

    def _dark_frame(self, parents):
        spec = dict(self.incumbent or self._nominal())
        manifest = compile_manifest(spec, np.linspace(-1000, 1000, 8), shutter="closed")
        return self._execute(manifest, parents, "dark frame")

    def _nominal(self):
        return dict(self.caps["reference"])

    def _reduce_flux(self, spec, fits, rivals):
        design = design_of(compile_manifest(spec, candidate_positions(spec)), caps=self.caps)
        dense_x = np.asarray(candidate_positions(spec), float)
        pred = self._predictions(fits, rivals, design, dense_x)
        top = ceiling(self.caps)
        peak = float(np.max(pred[0])) if pred else top
        factor = min(.9, .7*top/max(peak, 1.))
        new = dict(spec, power=max(1., spec["power"]*factor))
        if new["power"] <= 1. and factor < 1:
            new["exposure_s"] = max(BOUNDS["exposure_s"][0], spec["exposure_s"]*factor)
        return new

    # ------------------------------------------------------------ main loop
    def run(self):
        start = time.perf_counter()
        outcome, reason = "inconclusive", "budget exhausted"
        probe_props = []
        fits, post = self._fit()
        posterior_id = None
        for iteration in range(self.config["batches"]):
            self._evolve(fits, post, probe_props)
            fits, post = self._fit()
            posterior_id = self._append("posterior", inv.Posterior(self._posterior(post)),
                                        [self.events[-1]])
            stop = self._stop(fits, post)
            if stop:
                outcome, reason = stop
                break
            # Calibration first if the critic asks for it.
            if self.config["critic"] and self.batches and "dark-calibration" in {
                    k[0] for k in self.open}:
                batch, obs = self._dark_frame([posterior_id])
                self.open.pop(("dark-calibration", None), None)
                fits, post = self._fit()
                continue
            if iteration == 0 and self.config["start"]:
                # A proposal handed to the agent (by a user or a prior design step) goes
                # through the same guard; a rejection is logged and the search takes over.
                spec = dict(self.config["start"])
                pos = candidate_positions(spec)
                manifest = compile_manifest(spec, pos[::max(1, len(pos)//self.config["positions"])])
                first = self._append("proposal", inv.Proposal(dict(
                    specification=spec, manifest=manifest, source="handed-in start design")),
                    [posterior_id])
                batch, obs = self._execute(manifest, [first], "start design")
                self.start_refused = batch is None
                if batch is not None:
                    self.incumbent = spec
                    probe_props = self._probe(batch, obs, fits, post)
                    fits, post = self._fit()
                    continue
            target = None
            if ("pixel-response", None) in self.open and _pick(fits, post):
                target = ("binning", _pick(fits, post)[0])
            elif getattr(self, "need_precision", None) is not None:
                target = ("theta", self.need_precision)
            pending = [o for k, o in self.open.items()
                       if k[0] == "identifiability" and not o.get("confirmed")]
            if target is None and pending:
                names = pending[0]["names"]
                idx = [next(i for i, t in enumerate(self.population) if t.formula == n)
                       for n in names if any(t.formula == n for t in self.population)]
                if len(idx) == 2:
                    choice, rivals, prior, store = self._plan(fits, post, ("pair", *idx),
                                                              budget=2*self.config["search_budget"])
                    best = float(np.max(store.get("searched", np.zeros((2, 2)))))
                    if choice is None or best < critic.EQUIVALENT:
                        pending[0]["confirmed"] = True
                        self._append("decision", inv.Decision(
                            "equivalence confirmed by targeted search", names), [posterior_id])
                    else:
                        target = ("pair", *idx)
                else:
                    pending[0]["confirmed"] = True
            if target is None or target[0] != "pair":
                choice, rivals, prior, store = self._plan(fits, post, target)
                if choice is None and len(_pick(fits, post)) >= 2:
                    # Widen the topology sweep once before declaring the search exhausted.
                    choice, rivals, prior, store = self._plan(
                        fits, post, target, budget=3*self.config["search_budget"])
            if choice is None and target is None and len(_pick(fits, post)) >= 2:
                # Before giving up, search directly for a design separating the top pair.
                top = _pick(fits, post)[:2]
                pair_budget = 2*self.config["search_budget"]
                choice, rivals, prior, store = self._plan(fits, post, ("pair", *top),
                                                          budget=pair_budget)
                best = float(np.max(store.get("searched", np.zeros((2, 2)))))
                if choice is None and best < critic.EQUIVALENT:
                    self.equivalent = self._indistinguishable(top, best, pair_budget)
                    self._append("decision", inv.Decision(
                        "indistinguishable within searched domain",
                        [self.population[i].formula for i in top]), [posterior_id])
                    outcome, reason = ("indistinguishable within searched domain",
                                       "no admissible design found that separates the rivals")
                    break
                if choice is not None:
                    target = ("pair", *top)
            if choice is None:
                self._append("decision", inv.Decision("no admissible informative design",
                                                      ["search exhausted"]), [posterior_id])
                if target is not None and target[0] != "pair":
                    self.open.pop(("pixel-response", None), None)
                    continue
                outcome, reason = "search exhausted", "no admissible informative design found"
                break
            spec = choice["specification"]
            positions = np.asarray(candidate_positions(spec))[choice["selected"]].tolist()
            manifest = compile_manifest(spec, positions)
            proposal = self._append("proposal", inv.Proposal(dict(
                specification=spec, manifest=manifest, bits=choice["bits"], cost=choice["cost"],
                objective=self.config["design"])), [posterior_id])
            # Critic loop: up to two revisions before execution.
            for revision in range(3):
                verdict = check(manifest)
                objections = self._audit(fits, post, rivals if target is None else
                                         _pick(fits, post), manifest, verdict, store)
                if (self.config["live"] is True and self.config["critic"]
                        and revision == 0):
                    self._live_review(fits, post, spec, objections, proposal)
                for o in objections:
                    self._append("critique", inv.Critique(
                        f"{o['assumption']}: {o['rationale']}", o["severity"] == "block"),
                        [proposal])
                    self.ledger.append(dict(o, iteration=iteration, revision=revision))
                actionable = [o for o in objections
                              if o["proposed_test"]["action"] in ("reduce-flux", "add-positions",
                                                                  "change-design")]
                self._update_open(objections)
                if not actionable or revision == 2:
                    break
                spec, manifest = self._revise(spec, manifest, actionable, fits, post)
                proposal = self._append("proposal", inv.Proposal(dict(
                    specification=spec, manifest=manifest, revision=revision+1,
                    answering=[o["assumption"] for o in actionable])), [proposal])
            if any(o["severity"] == "block" for o in objections):
                self._append("decision", inv.Decision("withheld by critic",
                                                      [o["assumption"] for o in objections
                                                       if o["severity"] == "block"]), [proposal])
                continue
            if self.config["critic"] and ("dark-calibration", None) in self.open \
                    and not any(not b.open for b in self.batches):
                batch, obs = self._dark_frame([proposal])
                self.open.pop(("dark-calibration", None), None)
            batch, obs = self._execute(manifest, [proposal], "scan")
            if batch is None:
                continue
            self.incumbent = spec
            probe_props = self._probe(batch, obs, fits, post)
            fits, post = self._fit()
        else:
            fits, post = self._fit()
            stop = self._stop(fits, post, final=True)
            if stop:
                outcome, reason = stop
        return self._finish(fits, post, outcome, reason, posterior_id, time.perf_counter()-start)

    def _indistinguishable(self, idx, separation, budget):
        """What was actually established: a finite search, not an equivalence proof."""
        return dict(rivals=[self.population[i].formula for i in idx],
                    best_separation=separation, evaluations=budget,
                    domain=dict(bounds={k: list(v) for k, v in BOUNDS.items()},
                                modes=list(self.caps["modes"]), slits=[1, 2, 3],
                                angles=[None, 0, 45, 90]),
                    claim="No admissible design in the searched domain separated these rivals "
                          "by one standard deviation. This is not mathematical or observational "
                          "equivalence; a larger search, other apparatus or more precision may "
                          "separate them.")

    def _live_review(self, fits, post, spec, objections, parent):
        from agents import live as provider
        rivals = {self.population[i].formula: round(float(post[i]), 4) for i in _pick(fits, post)}
        try:
            items, transcript = provider.review(rivals, spec, [o["assumption"] for o in objections])
        except Exception as exc:  # provider failures are recorded, never fatal
            items, transcript = [], dict(error=type(exc).__name__)
        self._append("live-critique", inv.Analysis("live model critique (advisory)", dict(
            objections=items, transcript=transcript)), [parent])

    def _update_open(self, objections):
        present = set()
        for o in objections:
            if o["assumption"] == "identifiability":
                k = ("identifiability", tuple(sorted(o["names"])))
            else:
                k = (o["assumption"], tuple(o["proposed_test"].get("pair", ())) or None)
            if self.open.get(k, {}).get("confirmed"):
                o["confirmed"] = True
            present.add(k)
            self.open[k] = o
        for k in list(self.open):
            if k[0] in ("untested-rival", "saturation", "admission", "far-field",
                        "identifiability") and k not in present:
                self.open.pop(k)
        if "pixel-response" not in {p[0] for p in present}:
            self.open.pop(("pixel-response", None), None)

    def _revise(self, spec, manifest, objections, fits, post):
        rivals = _pick(fits, post)
        positions = list(manifest["specification"]["positions_um"])
        for o in objections:
            action = o["proposed_test"]["action"]
            if action == "reduce-flux":
                spec = self._reduce_flux(spec, fits, rivals)
            elif action == "add-positions":
                i, j = o["proposed_test"]["pair"]
                design = design_of(compile_manifest(spec, candidate_positions(spec)), caps=self.caps)
                dense_x = np.asarray(candidate_positions(spec), float)
                pred = self._predictions(fits, [rivals[i], rivals[j]], design, dense_x)
                if pred:
                    allowed = ~np.isin(dense_x.round(), np.round(positions))
                    extra, _ = greedy_information(pred[0], pred[1], [.5, .5], 4, self.nprng,
                                                  allowed=allowed)
                    positions = sorted(set(positions) | set(dense_x[extra].round().tolist()))
        return spec, compile_manifest(spec, positions)

    def _probe(self, batch, obs, fits, post):
        dark = [v for b in self.batches if not b.open for v in b.y.tolist()]
        s = batch.manifest["specification"]
        darks = [b for b in self.batches if not b.open]
        meta = dict(wavelength_nm=s["wavelength_nm"], distance_mm=s["distance_mm"],
                    separation_um=s["separation_um"], slit_um=s["slit_um"], slits=s["slits"],
                    tag_deg=s["tag_deg"], analyser_deg=s["analyser_deg"],
                    pitch_um=s["pitch_um"], exposure_ms=batch.manifest["execution"]["exposure_ms"],
                    dark_exposure_ms=darks[-1].manifest["execution"]["exposure_ms"] if darks else None)
        data = code_explorer.summarise(batch.x[batch.keep], batch.y[batch.keep], dark, meta)
        live = None
        if self.config["live"]:
            from agents import live as provider
            leader = self.population[int(np.argmax(post))].formula if len(post) else "none"
            mode = str(self.config["live"])
            live = (provider.session_source(mode.split(":", 1)[1], leader)
                    if mode.startswith("session:") else provider.probe_source(leader))
        try:
            record = code_explorer.probe(data, live)
        except Exception as exc:  # live provider failures must not stop the loop
            record = dict(status="failed", mode="live", error=f"{type(exc).__name__}: {exc}")
        self._append("probe", inv.Analysis("generated probe", {k: v for k, v in record.items()
                                                               if k != "stderr"}), [obs])
        return code_explorer.proposals(record)

    def _posterior(self, post):
        """Journal form: merged by formula, in [0, 1], summing to 1 within 1e-12."""
        out = {}
        for t, p in zip(self.population, post):
            v = float(p) if np.isfinite(p) and p > 0 else 0.
            out[t.formula] = out.get(t.formula, 0.) + v
        total = sum(out.values())
        if total <= 0:
            return {n: 1/len(out) for n in out}
        out = {n: v/total for n, v in out.items()}
        top = max(out, key=out.get)  # absorb rounding where it cannot go negative
        out[top] = min(1., max(0., out[top] + 1 - sum(out.values())))
        return out

    def _stop(self, fits, post, final=False):
        """Predeclared stopping rule (benchmarks/PROTOCOL.md)."""
        self.need_precision = None
        if not self.batches or not any(b.open for b in self.batches):
            return None
        leader = int(np.argmax(post))
        f = fits[leader]
        adequate = [i for i, g in enumerate(fits) if g.supported and g.adequate]
        if not adequate:
            self.inadequate_rounds += 1
            limit = 3 if self.config["evolve"] else 1
            if self.inadequate_rounds >= limit:
                return "all rejected", "no candidate passes the residual test"
            return None
        self.inadequate_rounds = 0
        if self.config["critic"]:
            concl = critic.audit_conclusion(dict(adequate=f.adequate, max_z=f.max_z,
                                                 censored=f.censored))
            for o in concl:
                self._append("critique", inv.Critique(f"{o['assumption']}: {o['rationale']}",
                                                      False), [self.events[-1]])
                self.ledger.append(dict(o, stage="conclusion"))
            for o in [o for k, o in self.open.items()
                      if k[0] == "identifiability" and o.get("confirmed")]:
                names = o["names"]
                idx = [i for i, t in enumerate(self.population) if t.formula in names]
                classes = {tuple(sorted(self.population[i].klass().items())) for i in idx}
                if len(classes) > 1 and sum(post[i] for i in idx) >= THRESHOLD:
                    self.equivalent = self._indistinguishable(idx, float(o["evidence"]),
                                                              2*self.config["search_budget"])
                    return ("indistinguishable within searched domain",
                            "no admissible design found that separates the rivals")
            blocking = [k for k in self.open if k[0] in ("untested-rival", "pixel-response",
                                                         "dark-calibration")]
            if concl or blocking:
                return None
        # Pool representations of the same physical class (e.g. a named theory and
        # its grammar translation); correctness is judged at class level.
        mine = self.population[leader].klass()
        pooled = sum(p for t, p in zip(self.population, post) if t.klass() == mine)
        if pooled >= THRESHOLD and f.adequate:
            interval = f.interval() if self.population[leader].params else None
            if interval and interval[1]-interval[0] > PRECISION and not final:
                self.need_precision = leader
                return None
            return "supported", "posterior threshold met with adequate residuals"
        return None

    def _finish(self, fits, post, outcome, reason, parent, runtime):
        leader = int(np.argmax(post)) if len(post) else None
        f = fits[leader] if leader is not None else None
        theory = self.population[leader] if leader is not None else None
        result = dict(
            outcome=outcome, reason=reason,
            leader=None if theory is None else theory.formula,
            leader_class=None if theory is None else theory.klass(),
            leader_kind=None if theory is None else theory.kind,
            posterior=float(post[leader]) if leader is not None else None,
            adequate=bool(f.adequate) if f and f.supported else False,
            interval=(f.interval() if f and f.supported and theory.params else None),
            theta=(f.theta.tolist() if f and f.supported else None),
            binning_posterior=(f.binning_posterior if f and f.supported else None),
            dark_excess=(dict(mean=f.dark, sd=f.dark_sd) if f and f.supported else None),
            equivalent=getattr(self, "equivalent", None),
            start_refused=getattr(self, "start_refused", None),
            batches=len(self.batches), dark_frames=sum(not b.open for b in self.batches),
            observations=self.observations, cost=round(self.cost, 4),
            rejected_candidates=self.rejections, objections=len(self.ledger),
            unresolved=[dict(assumption=k[0], rationale=o["rationale"]) for k, o in self.open.items()],
            runtime_s=round(runtime, 3), config=self.config,
            population=[t.formula for t in self.population])
        self._append("assessment", inv.Assessment(f"{outcome}: {reason}"), [parent])
        # Wall-clock time stays out of the journal so replays are byte-identical.
        self._append("summary", inv.Analysis("investigation summary",
                                             {k: v for k, v in result.items() if k != "runtime_s"}),
                     [self.events[-1]])
        return result
