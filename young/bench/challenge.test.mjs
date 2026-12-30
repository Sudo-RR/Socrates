import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import test from "node:test";
import assert from "node:assert/strict";
import { evaluate } from "./challenge.mjs";
const module = new WebAssembly.Module(readFileSync("engine.wasm")),
  spec = JSON.parse(readFileSync("objective.json"));
const old = {
    distance_mm: 750,
    separation_um: 248,
    slit_um: 40,
    pitch_um: 100,
  },
  next = { ...old, distance_mm: 990, pitch_um: 50 };
test("capability change, rejection and independent scoring", () => {
  const failure = evaluate(module, spec, [old, old, old]);
  assert.equal(failure.external, null);
  assert.equal(failure.attempts.length, 3);
  assert.equal(failure.attempts[0].spent, 0);
  assert.throws(() => evaluate(module, spec, [old, old, old, next]));
  assert.throws(() => evaluate(module, spec, [next, next]));
  const report = evaluate(module, spec, [old, next]);
  assert.deepEqual(report.external, report.baseline);
  assert.equal(report.traces.external.job.budget, spec.budget_detected);
  assert.equal(report.external.capStops, 3);
});
test("JSON Lines agent interface", () => {
  const p = spawnSync(process.execPath, ["agent.mjs", "objective.json"], {
    input: [old, next].map((x) => JSON.stringify(x)).join("\n"),
    encoding: "utf8",
  });
  assert.equal(p.status, 0);
  const [prompt, rejection, result] = p.stdout
    .trim()
    .split("\n")
    .map(JSON.parse);
  assert.equal(prompt.maxAttempts, 3);
  assert.deepEqual(rejection.inventory.pitch_um, [50]);
  assert.ok(result.external.complete);
});
