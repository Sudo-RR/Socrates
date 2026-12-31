import test from "node:test";
import assert from "node:assert/strict";
import {
  editor,
  template,
  validateAssembly,
  wire,
  envelopePairs,
  opticalRail,
  netlist,
  part,
} from "./assembly.mjs";
test("assembly edit, rail transfer and overlap", () => {
  const s = editor();
  assert.equal(opticalRail(s.get()), 750);
  s.edit((p) => (p.entities[2].position[0] = 1.24));
  assert.equal(opticalRail(s.get()), 990);
  s.edit((p) => (p.entities[2].position[0] = 0.25));
  assert.equal(envelopePairs(s.get()).length, 1);
  assert.throws(() => opticalRail(s.get()));
  s.undo();
  assert.equal(opticalRail(s.get()), 990);
  s.redo();
  assert.throws(() => opticalRail(s.get()));
});
test("reject spoofed types, unsupported coordinates, invented claims and cycles atomically", () => {
  const s = editor();
  for (const fn of [
    (p) => (p.verified = true),
    (p) => (p.blocks[0].outputs[0].unit = "V"),
    (p) => (p.entities[0].position[2] = 0.0001),
    (p) => (p.entities[2].position[0] = 6),
    (p) => p.theory.push({ declaration: "x", source: "x" }),
    (p) => {
      p.links = [wire("slits_2", "slits_2")];
    },
  ]) {
    assert.throws(() => s.edit(fn));
    assert.deepEqual(s.get(), template());
  }
});
test("typed graph rejects unit mismatch, missing paths and arbitrary optics", () => {
  const p = template(),
    x = part("scope", 4, 1500);
  p.entities.push(x.entity);
  p.blocks.push(x.block);
  assert.throws(() => opticalRail(p));
  p.links.push(wire("laser_1", "scope_4"));
  assert.throws(() => validateAssembly(p), /Incompatible/);
  const q = template();
  q.links.pop();
  assert.throws(() => opticalRail(q));
});
test("SPICE export is restricted to the known circuit and bounded parameters", () => {
  const q = template(true);
  assert.match(netlist(q, 1000, 2200), /R1 vin vout 1000\nC1 vout 0 2200p/);
  assert.throws(() => netlist(q, "1\n.end", 2));
  assert.throws(() => netlist(template(), 1, 2));
  q.links.pop();
  assert.throws(() => netlist(q, 1, 2));
});
import { archive } from "./archive.mjs";
import { plate, dimensions } from "./plate.mjs";
test("archive rejects authority and invalid geometry, including hole overlap", () => {
  const project = template(),
    coupon = Object.fromEntries(dimensions.map(([k, , v]) => [k, v]));
  const a = {
    format: "lab.assembly/1",
    project,
    coupon,
    resistance: 1000,
    capacitance: 2200,
    layout: Object.fromEntries(project.entities.map((e) => [e.id, [0, 0]])),
  };
  assert.deepEqual(archive(JSON.parse(JSON.stringify(a))), a);
  assert.throws(() => archive({ ...a, verified: true }));
  assert.throws(() => archive({ ...a, layout: {} }));
  assert.throws(() => archive({ ...a, coupon: { ...coupon, edge: 4 } }));
  assert.throws(() => plate({ ...coupon, width: 40, edge: 16 }));
  assert.throws(() => plate({ ...coupon, mesh: 0 }));
  assert.match(plate(coupon).geo, /BooleanDifference/);
});
