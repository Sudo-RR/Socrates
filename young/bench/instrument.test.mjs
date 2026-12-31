import test from "node:test";
import assert from "node:assert/strict";
import { guard, frame, calibration as s } from "./instrument.mjs";
const c = {
  w: 532,
  l: 750,
  d: 248,
  p: 100,
  a: 40,
  power: 1000,
  divisor: 100,
  ms: 10,
};
test("equality at each strict threshold and saturation before damage", () => {
  const run = (power, ms) =>
    guard({ ...c, power, ms, divisor: 1 }, { ...s, filter: 1 }).flags;
  assert.deepEqual(run(500, 1), ["irradiance"]);
  assert.deepEqual(run(250, 50), ["dose", "full-well"]);
  assert.deepEqual(run(250, 15), ["full-well"]);
  assert.deepEqual(run(250, 14), []);
});
test("exports absolute expected charge with live checks", () => {
  const reference = frame(c, s);
  assert.ok(Math.max(...reference) <= 800 && Math.max(...reference) > 700);
  assert.deepEqual(
    frame({ ...c, ms: 5 }, s),
    reference.map((x) => x / 2),
  );
  for (const change of [
    { interlock: false },
    { settled: false },
    { filter: 1 },
    { wavelength: 450 },
    { dark: 3 },
    { remaining: 9 },
    { online: false },
  ])
    assert.throws(() => frame(c, { ...s, ...change }));
  assert.throws(() => frame({ ...c, l: 3981 }, s));
});
