import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { recoverable, restore } from "./recovery.mjs";
import { campaign } from "./campaign.mjs";
const module = new WebAssembly.Module(readFileSync("engine.wasm")),
  spec = JSON.parse(readFileSync("objective.json"));
test("portable binding and fresh calibration after detector replacement", () => {
  const a = campaign(module, spec),
    b = campaign(module, spec, undefined, { site: "fixed" });
  assert.deepEqual(a.trace().spec, b.trace().spec);
  assert.notDeepEqual(a.trace().plan.setup, b.trace().plan.setup);
  const c = recoverable(module, spec);
  for (let i = 1; i <= 10; i++) c.advance(i === 7);
  const record = c.snapshot();
  assert.equal(record.prior.job.spent, 1500);
  assert.equal(record.prior.job.status, "stopped");
  assert.equal(
    record.active.job.events.find((e) => e.dark === 0).validFor,
    13500,
  );
  const d = restore(module, JSON.parse(JSON.stringify(record)));
  for (const r of [c, d]) while (r.status === "running") r.advance();
  assert.deepEqual(c.snapshot(), d.snapshot());
  assert.equal(c.status, "complete");
  assert.ok(c.snapshot().spent <= 15000);
  record.spent++;
  assert.throws(() => restore(module, record));
});
test("insufficient budget stops instead of reusing calibration", () => {
  const c = recoverable(module, { ...spec, budget_detected: 1500 });
  for (let i = 1; i <= 5; i++) c.advance(i === 5);
  assert.equal(c.status, "stopped");
  assert.equal(c.snapshot().prior, null);
});
