import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { challenge, simulate, replay, capture } from "./record.mjs";
import { draft } from "./study.mjs";
import { campaign } from "./campaign.mjs";
const module = new WebAssembly.Module(readFileSync("engine.wasm"));
const spec = JSON.parse(readFileSync("objective.json")),
  setup = JSON.parse(readFileSync("reference-setup.json"));
const d = draft(spec, setup);
test("replay detects changed claims, data, plan, origin and build", () => {
  const r = simulate(module, d, "build");
  assert.equal(r.outcome, "Peak targets met");
  assert.deepEqual(replay(module, JSON.parse(JSON.stringify(r)), "build"), r);
  for (const mutate of [
    (x) => (x.origin = "physical"),
    (x) => (x.build = "other"),
    (x) => x.trace.job.results[0].bins[0]++,
    (x) => (x.review.obligations[0].status = "proved"),
    (x) => (x.trace.plan.setup.pitch_um = 0),
  ]) {
    const bad = structuredClone(r);
    mutate(bad);
    assert.throws(() => replay(module, bad, "build"));
  }
});
test("interrupted and missed targets remain distinct", () => {
  const c = campaign(module, spec, setup);
  assert.throws(() => capture(module, d, c.trace(), "build"));
  c.lab.stop("sweep");
  const record = capture(module, d, c.trace(), "build");
  assert.equal(record.outcome, "Interrupted");
  assert.throws(() => replay(module, record, "build"));
  assert.equal(
    simulate(
      module,
      draft({ ...spec, minimum_peak_counts: 99999 }, setup),
      "build",
    ).outcome,
    "Peak target missed",
  );
});
test("bounded external proposals cannot modify objective or gain extra budget", () => {
  const a = challenge(module, spec, "build");
  a.intro.objective.budget_detected = 99999;
  assert(a.propose({ ...setup, objective: spec }).rejected);
  assert(a.propose({ ...setup, distance_mm: 200 }).rejected);
  const last = a.propose(setup);
  assert.deepEqual(last.record.review.study.objective, spec);
  assert.equal(last.remaining, 0);
  assert.throws(() => a.propose(setup));
  assert.equal(a.report().attempts.length, 3);
});
