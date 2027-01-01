import { test } from "node:test";
import assert from "node:assert/strict";
import { assess, rank, rms } from "./observatory/search.mjs";
test("rivals must use matching apparatus and finite equal-length pixels", () => {
  assert.throws(() => rms([1], [0, 1]));
  assert.throws(() => rms([NaN], [0]));
  assert.throws(() => rank([{ setup: 1 }, { setup: 2 }], 1), /mismatch/);
});
test("allow ambiguity, absence and rejection of the whole family", () => {
  const models = [{ prediction: [0] }, { prediction: [0.01] }];
  assert.match(assess(models, null, 0.02).result, /Inconclusive/);
  assert.match(assess(models, [0], 0.02).result, /multiple/);
  assert.match(assess(models, [1], 0.02).result, /All tested/);
});
