import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Lab } from "../../eac/runtime.mjs";
import { campaign, compile } from "./campaign.mjs";
const module = new WebAssembly.Module(readFileSync("engine.wasm"));
const spec = JSON.parse(readFileSync("objective.json"));
function finish(c) {
  for (let i = 0; i < 1100 && ["running", "queued"].includes(c.job.status); i++)
    c.lab.advance();
  return c.trace();
}
test("closed loop, conservation, reproducibility and external binding", () => {
  const t = finish(campaign(module, spec));
  assert.deepEqual(t, finish(campaign(module, spec)));
  assert.equal(t.job.status, "complete");
  assert.equal(t.job.results.length, 3);
  assert.ok(t.job.spent < t.job.budget);
  for (const x of t.job.results) {
    assert.equal(
      x.bins.reduce((a, b) => a + b),
      x.n,
    );
    assert.equal(x.reason, "threshold");
    assert.ok(Math.abs(x.expected_mm - x.estimated_mm) < 0.03);
  }
  assert.deepEqual(finish(campaign(module, spec, t.plan.setup)).job, t.job);
});
test("cap and preflight", () => {
  const j = finish(
    campaign(module, {
      ...spec,
      budget_detected: 1500,
      minimum_peak_counts: 9999,
    }),
  ).job;
  assert.equal(j.spent, 1500);
  assert.ok(j.results.every((x) => x.reason === "cap"));
  for (const invalid of [
    { seed: 0 },
    { wavelengths_nm: [532, 532] },
    { batch: 0 },
    { budget_detected: 1 },
    { unexpected: 1 },
  ])
    assert.throws(() => compile(module, { ...spec, ...invalid }));
  for (const distance_mm of [200, 3000, 751])
    assert.throws(() =>
      compile(module, spec, { ...compile(module, spec).setup, distance_mm }),
    );
});
test("interlocks preserve the last completed batch", () => {
  for (const [params, spent] of [
    [{ dark: 3 }, 0],
    [{ validFor: 500 }, 500],
  ]) {
    const t = finish(campaign(module, spec, undefined, params));
    assert.equal(t.job.status, "stopped");
    assert.equal(t.job.spent, spent);
  }
  const c = campaign(module, spec);
  for (let i = 0; i < 4; i++) c.lab.advance();
  c.lab.devices.get("laser").online = false;
  assert.equal(finish(c).job.spent, 500);
  assert.equal(c.job.status, "stopped");
  assert.ok([...c.lab.devices.values()].every((d) => !d.owner && !d.lease));
});
test("shared leases, independent jobs, cycles, budget and cancellation", () => {
  const l = new Lab(["x", "y"]);
  const submit = (id, r, step, after = []) =>
    l.submit(id, [{ id: "a", uses: [r], after }], 1, { step });
  assert.throws(() => submit("bad", "x", () => true, ["a"]));
  const a = submit("a", "x", () => false),
    b = submit("b", "x", () => true),
    c = submit("c", "y", (_, j, charge) => charge(2));
  l.advance();
  assert.equal(b.status, "queued");
  assert.equal(c.status, "stopped");
  assert.equal(c.spent, 0);
  l.stop(a.id);
  l.advance();
  assert.equal(b.status, "complete");
});
