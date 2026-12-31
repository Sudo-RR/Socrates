import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  draft,
  validate,
  parseStudy,
  history,
  editStudy,
  canonical,
  ordered,
  survey,
  request,
  preview,
} from "./study.mjs";
import { compile } from "./campaign.mjs";
const module = new WebAssembly.Module(readFileSync("engine.wasm"));
const fresh = () =>
  draft(
    JSON.parse(readFileSync("objective.json")),
    JSON.parse(readFileSync("reference-setup.json")),
  );
test("round trip and rejection of extra authority, spoofed theory and geometry", () => {
  const d = fresh();
  assert.deepEqual(parseStudy(canonical(d)), d);
  for (const mutate of [
    (x) => (x.verified = true),
    (x) => (x.setup.pitch_um = 0),
    (x) => (x.project.entities[2].position[0] = 0),
    (x) => (x.project.theory[0].source = "x"),
    (x) => (x.objective.wavelengths_nm = [500, 500]),
    (x) => (x.objective.seed = Infinity),
    (x) => (x.objective.budget_detected = 1),
  ]) {
    const bad = fresh();
    mutate(bad);
    assert.throws(() => validate(bad));
  }
  assert.throws(() => parseStudy(" ".repeat(64001)));
});
test("immutable history follows rail and discards redo on branch", () => {
  const h = history(fresh()),
    d = h.value;
  h.commit(editStudy(d, (x) => (x.setup.distance_mm = 3000)));
  assert.equal(h.value.project.entities[2].position[0], 3.25);
  h.undo();
  assert.deepEqual(h.value, d);
  h.redo();
  h.undo();
  h.commit(editStudy(d, (x) => x.project.links.pop()));
  assert.equal(h.canRedo, false);
  assert.throws(() => request(module, h.value), /Reconnect/);
});
test("reject loops and bypass links", () => {
  const { project: p } = fresh();
  assert.deepEqual(ordered(p.blocks, p.links), [
    "source",
    "aperture",
    "readout",
  ]);
  assert.throws(
    () =>
      ordered(p.blocks, [...p.links, { from: "readout:o", to: "source:i" }]),
    /feedback/,
  );
  assert.throws(() =>
    editStudy(
      fresh(),
      (d) => (d.project.links = [{ from: "source:wave", to: "readout:wave" }]),
    ),
  );
});
test("all 24 preview predictions match existing campaign compiler", () => {
  const data = fresh(),
    rows = survey(module, data);
  assert.equal(rows.length, 24);
  assert(rows.some((r) => r.compatible) && rows.some((r) => !r.compatible));
  for (const r of rows) {
    const d = draft(data.objective, r.setup);
    if (!r.compatible) {
      assert.throws(() => preview(module, d));
      continue;
    }
    const packet = request(module, d);
    assert.deepEqual(packet.plan, compile(module, d.objective, r.setup));
    assert.equal(packet.designInputs[0].events, 5000);
    assert.equal(packet.designInputs[0].wave_nm.hi, 452);
    assert.equal(new Set(packet.obligations.flatMap((x) => x.claims)).size, 20);
    assert(packet.obligations.every((x) => x.status === "pending"));
  }
});
