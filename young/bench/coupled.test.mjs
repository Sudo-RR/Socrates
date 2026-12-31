import test from "node:test";
import assert from "node:assert/strict";
import {
  initial as d,
  evaluate,
  project,
  parse,
  packet,
} from "./assurance.mjs";
import { solid } from "./solid.mjs";
import { materials, steady, mesh } from "./thermal.mjs";
import { transient } from "./control.mjs";
import { readout } from "./interference.mjs";
test("section areas integrate to CAD volumes", () => {
  for (const profile of ["Round", "Square"]) {
    const s = solid({ ...d, profile });
    assert(
      Math.abs(
        s.volume - s.segments.reduce((a, v) => a + v.area * v.length * 1e9, 0),
      ) < 1e-7,
    );
  }
  assert.throws(() => solid({ ...d, bore: 22 }));
  assert.throws(() => solid({ ...d, flange: 26 }));
});
test("series thermal resistance, balance, positive heat capacity and zero heat equilibrium", () => {
  for (const material of Object.keys(materials)) {
    const input = { ...d, material, loss: 0 },
      s = steady(input);
    const rise = solid(input).segments.reduce(
      (a, v) => a + (d.power * v.length) / (materials[material].k * v.area),
      0,
    );
    assert(Math.abs(s.tip - d.base - rise) < 1e-8);
    assert(Math.abs(s.residual) < 1e-8);
    assert(mesh(input).mass.every((m) => m > 0));
  }
  assert.equal(steady({ ...d, power: 0 }).movement, 0);
  assert(evaluate(d).thermal.within);
});
test("controllers remain bounded and every subsequent trip output is zero", () => {
  for (const control of ["PI", "Relay", "Constant"]) {
    const s = transient({ ...d, control, trip: 1 });
    const first = s.rows.findIndex((r) => r.phase === "Tripped");
    assert(first > 0);
    assert(
      s.rows.slice(first).every((r) => r.watts === 0 && r.phase === "Tripped"),
    );
    assert(s.rows.every((r) => r.watts >= 0 && r.watts <= d.power));
  }
  assert(Math.abs(transient(d).rows.at(-1).measured - d.target) < 0.05);
});
test("one implicit step conserves supplied heat including boundary and sink", () => {
  const m = mesh(d),
    dt = 0.5,
    u = m.advance(
      m.x.map(() => 0),
      d.power,
      dt,
    );
  const sum =
    u.reduce((a, v, i) => a + v * (m.mass[i] / dt + d.loss * m.weights[i]), 0) +
    u[1] * m.g[0];
  assert(Math.abs(sum - d.power) < 1e-9);
});
test("quarter-wave null, half-wave return, crossed polarisation and single path controls", () => {
  assert.equal(readout(d, 0).intensity, 1);
  assert(readout(d, d.wave / 4000).intensity < 1e-10);
  assert.equal(readout(d, d.wave / 2000).intensity, 1);
  assert(Math.abs(readout({ ...d, angle: 90 }, 0).intensity - 0.5) < 1e-10);
  assert.equal(readout({ ...d, arm: "Moving only" }, 0).intensity, 0.25);
  assert(
    evaluate({ ...d, period: 5 }).warnings.some((s) => s.includes("Phase")),
  );
  assert.deepEqual(evaluate(d).warnings, []);
});
test("requests propagate dependencies and cannot grant authority", async () => {
  const a = await packet(d, "test"),
    b = await packet({ ...d, wave: 650 }, "test"),
    c = await packet({ ...d, length: 90 }, "test");
  assert.deepEqual(
    a.claims.filter((x, i) => x.key !== b.claims[i].key).map((x) => x.id),
    ["O1", "A1"],
  );
  assert(
    a.claims.every(
      (x, i) => x.key !== c.claims[i].key && x.status === "pending",
    ),
  );
  assert.deepEqual(parse(JSON.stringify(project(d))), d);
  assert.throws(() => parse(JSON.stringify({ ...project(d), verified: true })));
  assert.throws(() => parse(JSON.stringify(a)));
});
test("stages change demand, reset on cool and reject undersampled programs", () => {
  const s = transient({ ...d, program: ["Ramp", "Half", "Cool"] });
  assert.equal(s.rows[0].setpoint, 0);
  assert.equal(s.rows[200].setpoint, d.target / 2);
  assert(s.rows.filter((r) => r.action === "Cool").every((r) => r.watts === 0));
  assert.throws(() =>
    transient({ ...d, program: ["Cool", "Hold", "Ramp"], time: 10, period: 5 }),
  );
  assert.throws(() => transient({ ...d, program: ["Unknown"] }));
});
