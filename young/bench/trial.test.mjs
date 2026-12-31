import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { trial, examples, intent, safe, select } from "./trial.mjs";
import { calibration } from "./instrument.mjs";
const mod = new WebAssembly.Module(readFileSync("engine.wasm"));
test("three attempts and perturbed frame", () => {
  const [a, b, c] = examples.map((e) => trial(mod, e.request, e.proposal));
  assert.deepEqual(a.flags, ["sampling"]);
  assert.equal(a.plans[0].pixels, 1.33);
  assert.deepEqual(b.flags, ["irradiance", "dose", "full-well"]);
  for (const x of [a, b]) {
    assert.equal(x.spent, 0);
    assert.deepEqual(x.frames, []);
    assert.equal(
      x.steps.some((s) => String(s).startsWith("expose")),
      false,
    );
  }
  assert.equal(c.status, "complete");
  assert.deepEqual(
    c.frames.map((f) => f.w),
    [450, 532, 650],
  );
  assert.equal(c.spent, 9130);
  assert.equal(trial(mod, intent, safe, { offset: 350 }).status, "review");
});
test("late fault, batching, target infeasible and input isolation", () => {
  const t = trial(mod, { ...intent, waves: [532, 532, 650] }, safe, {
    readback: (cmd) => ({
      ...calibration,
      wavelength: cmd.w,
      online: cmd.w !== 650,
    }),
  });
  assert.equal(t.frames.length, 2);
  assert.deepEqual(t.flags, ["interlock"]);
  assert.equal(t.steps.filter((x) => x === "tune 532").length, 1);
  assert.equal(select(532, 500, 0, 1).error, "infeasible");
  assert.equal(
    trial(mod, intent, { ...safe, interlock: true }).status,
    "blocked",
  );
  assert.equal(trial(mod, { ...intent, budget: 100 }, safe).spent, 0);
});
