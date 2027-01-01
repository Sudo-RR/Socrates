import { coupled } from "./coupled.mjs";
let hasCoupled = false;
import { designer } from "./designer.mjs";
let loadedAssembly = false;
import { studio } from "./studio.mjs";
import { station } from "./station.mjs";
import { recoverable } from "./recovery.mjs";
import { evaluate } from "./challenge.mjs";
import { review } from "./evidence.mjs";
import fixture from "./synthetic-pairs.json";
import recorded from "./challenge-result.json";
import { campaign } from "./campaign.mjs";
import objective from "./objective.json";
let measured = null;
import { initPanels, refresh } from "./panels.js";
import bytes from "./engine.wasm";
import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
const $ = (id) => document.getElementById(id);
const rust = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const stage = $("stage"),
  plot = $("plot"),
  ctx = plot.getContext("2d");
let total = 0,
  active = false,
  n,
  blocked,
  expected,
  design,
  color,
  delta,
  slots = [],
  showWaves = true;
const fields = [
  ["wave_nm", "Wavelength λ", 380, 780, 531, "nm", 2],
  ["distance_mm", "Screen distance L", 100, 4000, 990, "mm", 20],
  ["separation_um", "Slit separation d", 100, 800, 248, "µm", 4],
  ["slit_um", "Slit width a", 5, 90, 40, "µm", 0],
  ["pitch_um", "Pixel pitch p", 0, 5, 2, "µm", 6],
];
const pitches = [25, 50, 100, 125, 200, 250];
for (const [key, title, min, max, val] of fields) {
  const label = document.createElement("label");
  label.innerHTML =
    '<span class="row">' +
    title +
    '<output id="' +
    key +
    'V"></output></span><input type="range" id="' +
    key +
    '" min="' +
    min +
    '" max="' +
    max +
    '" value="' +
    val +
    '">';
  $("fields").append(label);
  $(key).oninput = () => {
    $("preset").selectedIndex = 4;
    configure();
  };
}
let scene,
  renderer,
  camera,
  controls,
  detector,
  slit,
  beam,
  light,
  texture,
  fan,
  waves,
  labels = [],
  screen,
  frameDirty = true;
const strip = document.createElement("canvas");
strip.width = 1200;
strip.height = 190;
const ink = strip.getContext("2d");
function bench() {
  renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  stage.append(renderer.domElement);
  scene = new T.Scene();
  camera = new T.OrthographicCamera(-7, 7, 4, -4, 0.1, 100);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enablePan = false;
  controls.minZoom = 0.63;
  controls.maxZoom = 3;
  controls.maxPolarAngle = 1.51;
  controls.addEventListener("change", () => (frameDirty = true));
  function view(top = false) {
    camera.position.set(...(top ? [0, 20, 0.01] : [7, 7.6, 17]));
    camera.zoom = 1;
    controls.target.set(0, 1, 0);
    controls.update();
  }
  $("top").onclick = () => view(true);
  $("home").onclick = () => view();
  view();
  const sun = new T.DirectionalLight(0xfff4db, 3);
  sun.position.set(-3, 8, 4);
  const rim = new T.DirectionalLight(0x88bbff, 4);
  rim.position.set(4, 3, -7);
  scene.add(sun, rim, new T.HemisphereLight(0xeafaff, 0x607b93, 1.65));
  const steel = 0x8699aa,
    dark = 0x26323f,
    black = 0x0b121b;
  function mesh(parent, geo, mat, x, y, z) {
    let m = new T.Mesh(
      geo,
      typeof mat === "number"
        ? new T.MeshStandardMaterial({
            color: mat,
            metalness: 0.54,
            roughness: 0.38,
          })
        : mat,
    );
    parent.add(m);
    m.position.set(x, y, z);
    return m;
  }
  const box = (g, x, y, z, w, h, d, c) =>
    mesh(g, new T.BoxGeometry(w, h, d), c, x, y, z);
  function cylinder(g, x, y, z, r, h, c, axis = "y") {
    let m = mesh(g, new T.CylinderGeometry(r, r, h, 48), c, x, y, z);
    if (axis === "x") m.rotation.z = Math.PI / 2;
    if (axis === "z") m.rotation.x = Math.PI / 2;
    return m;
  }
  box(scene, 0, -0.23, 0, 12.7, 0.42, 4.6, dark);
  const tile = document.createElement("canvas");
  tile.width = tile.height = 80;
  let t = tile.getContext("2d");
  t.fillStyle = "#334559";
  t.fillRect(0, 0, 80, 80);
  for (let [r, c, y] of [
    [10, "#6a8099", 42],
    [10, "#152333", 40],
    [6, "#070f16", 40],
  ]) {
    t.fillStyle = c;
    t.beginPath();
    t.arc(40, y, r, 0, 7);
    t.fill();
  }
  const map = new T.CanvasTexture(tile);
  map.wrapS = map.wrapT = T.RepeatWrapping;
  map.repeat.set(33, 12);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  box(
    scene,
    0,
    0,
    0,
    12.7,
    0.04,
    4.6,
    new T.MeshStandardMaterial({ map, metalness: 0.3 }),
  );
  for (let z of [-0.49, 0.49]) box(scene, 0, 0.1, z, 12, 0.15, 0.12, steel);
  for (let i = 0; i < 101; i++)
    box(
      scene,
      -6 + i * 0.12,
      0.024,
      1.92,
      0.013,
      0.01,
      i % 10 ? 0.12 : 0.28,
      steel,
    );
  function mount(x, name, y) {
    const g = new T.Group();
    scene.add(g);
    g.position.x = x;
    box(g, 0, 0.24, 0, 1.14, 0.18, 1.55, black);
    box(g, 0, 0.35, 0, 1, 0.07, 1.4, steel);
    cylinder(g, 0, 0.73, 0, 0.25, 0.72, dark);
    cylinder(g, 0, 1.16, 0, 0.14, 0.7, steel);
    cylinder(g, 0, 0.83, 0.34, 0.115, 0.38, black, "z");
    const tag = document.createElement("span");
    tag.className = "pin";
    tag.textContent = name;
    stage.append(tag);
    labels.push([tag, g, y]);
    return g;
  }
  const src = mount(-4.6, "01  SOURCE", 2.32);
  cylinder(src, 0, 1.8, 0, 0.43, 1.93, dark, "x");
  for (let i = -8; i < 9; i++)
    cylinder(src, i * 0.108, 1.8, 0, 0.46, 0.037, black, "x");
  for (let i of [-1, 1]) cylinder(src, i, 1.8, 0, 0.44, 0.15, steel, "x");
  cylinder(src, 1.23, 1.8, 0, 0.27, 0.35, black, "x");
  light = new T.MeshBasicMaterial();
  cylinder(src, 1.41, 1.8, 0, 0.16, 0.02, light, "x");
  slit = mount(-1.3, "02  SLITS", 2.94);
  box(slit, 0, 1.8, 0, 0.18, 2, 1.72, dark);
  box(slit, 0.1, 1.8, 0, 0.03, 1.46, 1.36, black);
  for (let sign of [-1, 1]) {
    let slot = box(slit, 0.13, 1.8, 0, 0.02, 1.15, 0.05, light);
    slots.push(slot);
    for (let k of [-1, 1])
      cylinder(
        slit,
        0.12,
        1.8 + sign * 0.86,
        k * 0.71,
        0.057,
        0.06,
        steel,
        "x",
      );
  }
  detector = mount(4, "03  DETECTOR", 3.03);
  box(detector, 0, 1.8, 0, 0.22, 2.2, 3.4, black);
  texture = new T.CanvasTexture(strip);
  texture.colorSpace = T.SRGBColorSpace;
  screen = box(
    detector,
    0,
    1.8,
    0,
    0.24,
    1.98,
    3.18,
    new T.MeshBasicMaterial({ map: texture }),
  );
  beam = cylinder(scene, -2.25, 1.8, 0, 0.026, 1.9, light, "x");
  const geom = new T.BufferGeometry();
  geom.setAttribute(
    "position",
    new T.Float32BufferAttribute([0, 0, 0, 1, 0, -1.5, 1, 0, 1.5], 3),
  );
  fan = mesh(
    scene,
    geom,
    new T.MeshBasicMaterial({
      side: T.DoubleSide,
      transparent: true,
      opacity: 0.19,
      depthWrite: false,
      blending: T.AdditiveBlending,
    }),
    -1.15,
    1.8,
    0,
  );
  waves = new T.Group();
  scene.add(waves);
  $("waves").onclick = () => {
    showWaves = !showWaves;
    waves.visible = showWaves;
    $("waves").textContent = showWaves ? "Hide waves" : "Wavefronts";
    frameDirty = true;
  };
  $("waves").textContent = "Hide waves";
  new ResizeObserver(() => {
    const w = stage.clientWidth,
      h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    let half = Math.max(7.1, (3.32 * w) / h);
    Object.assign(camera, {
      left: -half,
      right: half,
      top: (half * h) / w,
      bottom: (-half * h) / w,
    });
    camera.updateProjectionMatrix();
    frameDirty = true;
  }).observe(stage);
}
function updateBench(w, l, d, a) {
  if (!camera) return;
  detector.position.x = 1.55 + 3.7 * Math.sqrt(l / 4000);
  fan.scale.x = detector.position.x + 1;
  fan.material.color.set(color);
  light.color.set(color);
  slots[1].visible = $("mode").selectedIndex !== 1;
  for (let i = 0; i < 2; i++) {
    slots[i].position.z = (i ? 1 : -1) * d * 0.0007;
    slots[i].scale.z = a * 0.024;
  }
  for (let child of waves.children) {
    child.geometry.dispose();
    child.material.dispose();
  }
  waves.clear();
  waves.visible = showWaves;
  for (let s of slots.filter((x) => x.visible))
    for (let r = 0.15; r < fan.scale.x; r += w * 0.00065) {
      let points = [];
      for (let i = -20; i <= 20; i++) {
        let theta = i * 0.05 * Math.atan(1.35 / fan.scale.x);
        points.push(
          new T.Vector3(
            -1.15 + r * Math.cos(theta),
            1.82,
            s.position.z + r * Math.sin(theta),
          ),
        );
      }
      waves.add(
        new T.Line(
          new T.BufferGeometry().setFromPoints(points),
          new T.LineBasicMaterial({ color, transparent: true, opacity: 0.6 }),
        ),
      );
    }
  frameDirty = true;
}
try {
  bench();
} catch (e) {
  camera = null;
  stage.querySelector(".hud").textContent =
    "3D unavailable · Enable WebGL 2. Detector simulation still works.";
}
function configure() {
  measured = null;
  active = false;
  total = 0;
  part = 0;
  design = { width_um: [30000, 30100], events: +$("target").value };
  delta = [20, 10, 10, 10, 20][$("preset").selectedIndex];
  let values = fields.map(([key, , , , , unit, tol], i) => {
    const control = $(key);
    let x = +control.value;
    control.style.setProperty(
      "--pos",
      ((x - control.min) / (control.max - control.min)) * 100 + "%",
    );
    if (i === 4) x = pitches[x];
    $(key + "V").textContent = x + " " + unit;
    design[key] = tol ? [x, x + (i === 1 ? delta : tol)] : x;
    return x;
  });
  const [w, l, d, a] = values;
  rust.configure(...values, delta, 42, 1);
  const control = (baseline = Array.from({ length: rust.metric(3) }, (_, i) =>
    rust.probability(i),
  ));
  blocked = rust.configure(...values, delta, 42, $("mode").selectedIndex);
  n = rust.metric(3);
  expected = Array.from({ length: n }, (_, i) => rust.probability(i));
  // Consistent false-colour transfer across wavelengths. Values remain in nm.
  color = "#379fff";
  refresh(
    design,
    { control, current: expected },
    rust.metric(0),
    $("mode").selectedIndex,
  );
  updateBench(w, l, d, a);
  $("sampling").textContent = rust.metric(1).toFixed(3);
  $("coverage").textContent = rust.metric(2).toFixed(2);
  $("spacing").textContent = rust.metric(0).toFixed(3) + " mm";
  $("gate").textContent = blocked
    ? blocked & 1
      ? "Blocked · Increase distance or reduce pixel pitch."
      : "Blocked · Reduce distance to fit five periods."
    : "Pass · Both geometric checks hold across the tolerance range.";
  $("gate").dataset.blocked = String(!!blocked);
  $("run").disabled = !!blocked;
  $("run").textContent = "Start run";
  $("run").dataset.running = "false";
  ink.fillStyle = "#020913";
  ink.fillRect(0, 0, 1200, 190);
  draw();
}
function counts() {
  if (measured) return measured;
  return expected.map((_, i) => rust.count(i));
}
function draw() {
  let bins = counts(),
    exposure = total || design.events,
    peak = Math.max(1, ...bins, ...expected.map((p) => p * exposure));
  plot.width = 1200;
  plot.height = 340;
  $("displayMode").textContent = total ? "Acquired" : "Prediction";
  if (total) ctx.drawImage(strip, 0, 0);
  else {
    ctx.fillStyle = "#020913";
    ctx.fillRect(0, 0, 1200, 190);
    ctx.fillStyle = color;
    const max = Math.max(...expected);
    expected.forEach((v, i) => {
      ctx.globalAlpha = max ? Math.sqrt(v / max) : 0;
      ctx.fillRect((1200 * i) / n, 10, 1200 / n, 170);
    });
    ctx.globalAlpha = 1;
  }
  ctx.strokeStyle = "#1c344f";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = 0; x <= 1200; x += 100) {
    ctx.moveTo(x, 200);
    ctx.lineTo(x, 336);
  }
  for (let y = 206; y <= 336; y += 32.5) {
    ctx.moveTo(0, y);
    ctx.lineTo(1200, y);
  }
  ctx.stroke();
  ctx.fillStyle = "#57c6ff";
  bins.forEach((v, i) =>
    ctx.fillRect((i * 1200) / n, 336, 1200 / n, (-130 * v) / peak),
  );
  ctx.beginPath();
  expected.forEach((v, i) =>
    ctx.lineTo(((i + 0.5) * 1200) / n, 336 - (130 * v * exposure) / peak),
  );
  ctx.lineWidth = 3;
  ctx.strokeStyle = "#f3c988";
  ctx.stroke();
  $("total").textContent =
    total.toLocaleString() +
    " / " +
    design.events.toLocaleString() +
    " photons";
  $("progress").max = design.events;
  $("progress").value = total;
  $("save").disabled = total === 0;
  consoleUI.update({
    total,
    design,
    bins,
    expected,
    baseline,
    blocked,
    active,
    color,
  });
  if (camera) {
    texture.needsUpdate = true;
    frameDirty = true;
  }
}
$("preset").onchange = () => {
  fields.forEach(
    ([key, , , , value], i) =>
      ($(key).value =
        i === 1 ? [990, 180, 200, 3000][$("preset").selectedIndex] : value),
  );
  configure();
};
$("mode").onchange = configure;
$("target").onchange = configure;
$("reset").onclick = configure;
$("run").onclick = () => {
  if (total === design.events) configure();
  active = !active;
  $("run").dataset.running = String(active);
  consoleUI.note(active ? "Acquisition started" : "Acquisition paused");
  $("run").textContent = active ? "Pause" : "Resume";
};
$("save").onclick = () => {
  let a = document.createElement("a");
  a.download = "young-run.json";
  a.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            mode: "unverified-rust-simulation",
            illumination: $("mode").value,
            design,
            seed: 42,
            detected: total,
            counts: counts(),
            probabilities: expected,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
let prev = 0,
  part = 0;
function frame(now) {
  if (active) {
    part += (Math.min(100, now - prev) * $("rate").value) / 1000;
    ink.fillStyle = color;
    ink.globalAlpha = 0.73;
    while (part >= 1 && total < design.events) {
      let i = rust.hit();
      if (i < 0) {
        active = false;
        break;
      }
      ink.fillRect(
        ((i + 0.5) * 1200) / n - 1,
        4 + ((total * 0.61803398875) % 1) * 180,
        2.6,
        2.6,
      );
      total++;
      part--;
    }
    ink.globalAlpha = 1;
    if (total === design.events) {
      active = false;
      part = 0;
      $("run").textContent = "Replay";
      $("run").dataset.running = "false";
    }
    draw();
  }
  prev = now;
  if (camera && active && showWaves && !reduced) {
    waves.position.x = ((now % 600) / 600) * design.wave_nm[0] * 0.00032;
    frameDirty = true;
  } else if (camera && waves.position.x) {
    waves.position.x = 0;
    frameDirty = true;
  }
  if (camera && frameDirty) {
    renderer.render(scene, camera);
    frameDirty = false;
    for (let [tag, g, y] of labels) {
      let v = new T.Vector3(g.position.x, y, 0).project(camera);
      tag.style.left = (v.x + 1) * 50 + "%";
      tag.style.top = (1 - v.y) * 50 + "%";
      tag.hidden = v.y > 0.64 || Math.abs(v.x) > 0.88;
    }
  }
  requestAnimationFrame(frame);
}
initPanels();
const consoleUI = station({ scene, $ });
let baseline;
configure();
requestAnimationFrame(frame);
$("objective").value = JSON.stringify(objective, null, 2);
let session,
  timer,
  backup,
  report,
  disconnect = false;
$("strategy").onchange = () => {
  const mode = $("strategy").value;
  $("policy").textContent = {
    single: "Use a proposed setup or local search",
    recover: "Disconnect the detector to switch stations",
    agent: "Recorded proposals · fixed objective · no AI call",
  }[mode];
  $("proposal").disabled = mode !== "single";
  $("objective").disabled = mode === "agent";
};
function inspect(data) {
  const { spec, plan } = session.trace();
  const result = review(spec, plan.setup, data);
  $("verdict").textContent = [
    result.origin + " · provenance unverified",
    ...result.rows.map(
      (x) =>
        x.w +
        " nm   " +
        x.measured_mm.toFixed(3) +
        " ± " +
        x.u_mm.toFixed(3) +
        " mm   " +
        (x.flags.join(", ") || "No screening flags"),
    ),
  ].join("\n");
}
$("example").onclick = () => {
  try {
    inspect(fixture);
  } catch (e) {
    $("verdict").textContent = e.message;
  }
};
$("observations").onchange = async (e) => {
  const f = e.target.files[0],
    target = session;
  if (!f) return;
  try {
    if (f.size > 1000000) throw Error("File exceeds 1 MB");
    const data = JSON.parse(await f.text());
    if (session === target) inspect(data);
  } catch (err) {
    $("verdict").textContent = err.message;
  }
  e.target.value = "";
};
function lock(busy) {
  $("benchTab").disabled = busy;
  $("reviewTab").disabled = busy;
  $("studioTab").disabled = busy;
  $("assemblyTab").disabled = busy;
  $("coupledTab").disabled = busy;
  for (const id of ["rate", "target"]) $(id).closest("label,div").hidden = true;
  for (const el of document.querySelectorAll(
    "aside input,aside select,#reset,#run,#save",
  ))
    el.disabled = true;
  for (const id of [
    "strategy",
    "objective",
    "proposal",
    "launch",
    "observations",
    "example",
  ])
    $(id).disabled = busy;
  if (!busy) $("strategy").onchange();
  for (const id of ["cancel", "fault"]) $(id).hidden = !busy;
  for (const id of ["manual", "trace"]) $(id).hidden = busy;
}
let onStudyEnd;
function stepCampaign() {
  if (backup && ["running", "queued"].includes(backup.status)) {
    backup.advance(disconnect);
    disconnect = false;
    if (session !== backup.current) {
      session = backup.current;
      configure();
    }
  } else if (!backup) session.lab.advance();
  const { job, trace } = session;
  const { plan } = trace(),
    c = job.current;
  if (c && !c.n) {
    const a = plan.setup;
    $("preset").selectedIndex = 4;
    $("mode").selectedIndex = 0;
    [
      c.w,
      a.distance_mm,
      a.separation_um,
      a.slit_um,
      pitches.indexOf(a.pitch_um),
    ].forEach((v, i) => ($(fields[i][0]).value = v));
    configure();
    design.events = plan.cap;
    draw();
  }
  if (c?.bins) {
    measured = c.bins;
    total = c.n;
    ink.fillStyle = "#020913";
    ink.fillRect(0, 0, 1200, 190);
    ink.fillStyle = color;
    ink.globalAlpha = 0.73;
    measured.forEach((v, i) => {
      for (let k = 0; k < v; k++)
        ink.fillRect(
          ((i + 0.5) * 1200) / n - 1,
          4 + ((k * 0.618034 + i * 0.317) % 1) * 180,
          2.6,
          2.6,
        );
    });
    ink.globalAlpha = 1;
    draw();
  }
  const running = ["running", "queued"].includes(job.status);
  const rec = backup?.snapshot();
  $("phases").replaceChildren(
    ...job.graph.map((s) => {
      const el = document.createElement("span");
      el.dataset.status = s.status;
      el.textContent = s.id;
      el.title = s.status;
      return el;
    }),
  );
  lock(running);
  const event = job.events.at(-1);
  if (event?.start || event?.reason || !running)
    consoleUI.note(event?.reason || event?.start || job.status);
  $("state").textContent = [
    event?.reason ||
      (running ? job.graph.find((s) => s.status !== "done").id : job.status),
    (rec?.spent ?? job.spent) +
      " / " +
      (rec?.spec.budget_detected ?? job.budget) +
      " detections",
    rec?.prior
      ? "Detector offline → fixed station · new calibration"
      : report
        ? "First proposal rejected → revised setup · baseline " +
          report.baseline.spent +
          " hits"
        : plan.source,
    "rail " + plan.setup.distance_mm + " mm",
  ].join("   ·   ");
  $("results").replaceChildren(
    ...job.results.map((r) => {
      const el = document.createElement("div");

      const label = document.createElement("small");
      label.textContent =
        r.w +
        " nm · " +
        r.n +
        " hits · " +
        (r.reason === "cap" ? "Target missed" : "Peak reached");
      if (r.reason === "cap") label.style.color = "#ffc58c";
      const value = document.createElement("h2");
      value.textContent = r.estimated_mm.toFixed(3) + " mm";
      el.append(label, value, "Model " + r.expected_mm.toFixed(3) + " mm");
      return el;
    }),
  );
  $("log").textContent = job.events.map((e) => JSON.stringify(e)).join("\n");
  if (running) timer = setTimeout(stepCampaign, 160);
  else if (onStudyEnd) {
    const finish = onStudyEnd;
    onStudyEnd = null;
    finish(session.trace());
  }
}
$("launch").onclick = () => {
  try {
    const mode = $("strategy").value,
      module = new WebAssembly.Module(bytes);
    const spec =
      mode === "agent" ? recorded.spec : JSON.parse($("objective").value);
    const proposal = $("proposal").value.trim();
    const recovery = mode === "recover" ? recoverable(module, spec) : null;
    const evaluation =
      mode === "agent"
        ? evaluate(
            module,
            spec,
            recorded.attempts.map((x) => x.proposal),
          )
        : null;
    session =
      recovery?.current ??
      (evaluation
        ? campaign(module, spec, evaluation.attempts.at(-1).proposal, {
            site: "fixed",
          })
        : campaign(module, spec, proposal ? JSON.parse(proposal) : undefined));
    backup = recovery;
    report = evaluation;
    disconnect = false;
    $("verdict").textContent = "";
  } catch (e) {
    $("state").textContent = "Rejected · " + e.message;
    return;
  }
  active = false;
  configure();
  stepCampaign();
};
$("cancel").onclick = () => {
  clearTimeout(timer);
  session.lab.stop("sweep");
  stepCampaign();
};
$("fault").onclick = () => {
  if (backup) disconnect = true;
  else session.lab.devices.get("detector").online = false;
};
$("manual").onclick = () => {
  for (const id of ["rate", "target"])
    $(id).closest("label,div").hidden = false;
  for (const el of document.querySelectorAll("aside input,aside select,#reset"))
    el.disabled = false;
  $("manual").hidden = true;
  configure();
};
$("trace").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          backup?.snapshot() ??
            (report
              ? {
                  attempts: report.attempts,
                  baseline: report.baseline,
                  actual: session.trace(),
                }
              : session.trace()),
          null,
          2,
        ),
      ],
      {
        type: "application/json",
      },
    ),
  );
  a.download = "campaign.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

import { trial, examples } from "./trial.mjs";
function showAttempt(i) {
  const e = examples[Math.min(i, 2)];
  const t = trial(new WebAssembly.Module(bytes), e.request, e.proposal, {
    offset: i === 3 ? 350 : 0,
  });
  $("caseName").textContent = i === 3 ? "Alignment drift" : e.title;
  Array.from($("attempts").children).forEach((b, j) =>
    b.setAttribute("aria-pressed", String(i === j)),
  );
  const plan = t.plans[0],
    check = t.steps.find((s) => s.check)?.check;
  const rows =
    i === 0
      ? [
          ["Wavelength", plan.w + " nm"],
          ["Screen distance", plan.l + " mm"],
          ["Slit separation", plan.d + " µm"],
          ["Pixel pitch", plan.p + " µm"],
          ["Fringe spacing", (plan.w * plan.l) / plan.d + " µm"],
        ]
      : i === 1
        ? [
            ["Peak / limit", check.peak + " / 2000"],
            ["Dose / limit", check.dose + " / 50000"],
            ["Charge / limit", check.charge + " / 30000"],
          ]
        : t.frames.map((f) => [
            f.w + " nm",
            f.electrons + " e⁻ · RMS " + f.rms.toFixed(2),
          ]);
  $("record").replaceChildren(
    ...rows.map(([k, v]) => {
      const el = document.createElement("div"),
        value = document.createElement("b");
      value.textContent = v;
      el.append(k, value);
      return el;
    }),
  );
  const msg = $("decision");
  msg.style.color = t.status === "complete" ? "#69e6c3" : "#ffc58c";
  const sample = t.plans?.find((p) => p.error === "sampling");
  const drift = t.frames.filter((f) => f.drift);
  const { power, divisor, ms } = t.proposal;
  const info =
    t.status === "blocked"
      ? sample
        ? sample.pixels.toFixed(2) + " pixels per fringe · minimum 4"
        : t.flags.join(" / ")
      : drift.length
        ? drift.length + " frames above 5 e⁻ RMS · injected shift 350 µm"
        : (divisor === 100 ? "ND2" : "Unfiltered") +
          " · " +
          ms +
          " ms · " +
          power +
          " power units";
  msg.textContent = [
    { blocked: "Blocked", complete: "Accepted", review: "Review" }[t.status],
    info,
    t.spent + " simulated electrons",
  ].join(" · ");
  $("audit").textContent = JSON.stringify(
    t,
    (k, v) => (k === "counts" ? undefined : v),
    2,
  );
  const canvas = $("frames"),
    ctx = canvas.getContext("2d");
  canvas.style.display = t.frames.length ? "block" : "none";
  ctx.clearRect(0, 0, 1100, 180);
  t.frames.forEach((f, j) => {
    ctx.fillStyle = ["#7fbaff", "#69e6c3", "#ff886c"][j];
    ctx.font = "bold 25px system-ui";
    ctx.fillText(f.w + " nm", 3, 42 + 60 * j);
    f.counts.forEach((v, k) =>
      ctx.fillRect(
        95 + (1000 * k) / f.counts.length,
        56 + j * 60,
        1000 / f.counts.length,
        (-48 * v) / Math.max(1, f.peak),
      ),
    );
  });
}
[...examples.map((e) => e.title), "Inject drift"].forEach((title, i) => {
  const b = document.createElement("button");
  b.textContent = i + 1 + " · " + title;
  b.onclick = () => showAttempt(i);
  $("attempts").append(b);
});
showAttempt(0);
function workspace(id) {
  if (active && id !== "benchTab") $("run").click();
  const review = id === "reviewTab",
    campaignView = id === "campaignTab";
  for (const b of $("work").children)
    b.setAttribute("aria-pressed", String(b.id === id));
  $("trials").hidden = !review;
  $("campaign").hidden = !campaignView;
  const assembling = id === "assemblyTab",
    editing = id === "studioTab";
  const studyMode = id === "coupledTab";
  $("coupled").hidden = !studyMode;
  document.querySelector("main > details").hidden = studyMode;
  if (studyMode && !hasCoupled) {
    coupled();
    hasCoupled = true;
  }
  $("assembly").hidden = !assembling;
  document.querySelector("h1").textContent = studyMode
    ? "Thermal interferometer"
    : assembling
      ? "Apparatus design"
      : "Young’s double slit";
  if (assembling && !loadedAssembly) {
    designer((l) => {
      bindRail(l);
      workspace("studioTab");
    });
    loadedAssembly = true;
  }
  $("studio").hidden = !editing;
  document.querySelector(".grid").hidden =
    studyMode || assembling || review || editing;
  $("actions").hidden =
    studyMode || assembling || review || editing || campaignView;
  if (id === "benchTab" && !$("manual").hidden) $("manual").click();
  frameDirty = true;
}
for (const b of $("work").children) b.onclick = () => workspace(b.id);
$("manual").addEventListener("click", () => workspace("benchTab"));

const bindRail = studio(
  new WebAssembly.Module(bytes),
  ({ objective, setup }, finish) => {
    $("strategy").value = "single";
    $("strategy").onchange();
    $("objective").value = JSON.stringify(objective, null, 2);
    $("proposal").value = JSON.stringify(setup, null, 2);
    workspace("campaignTab");
    onStudyEnd = finish;
    $("launch").click();
    if (!$("studioTab").disabled) onStudyEnd = null;
  },
);

// The pack preview uses frozen relative pixel means, never simulated hits.
window.addEventListener("profile-preview", ({detail}) => {
  ink.fillStyle = "#020913";
  ink.fillRect(0, 0, strip.width, strip.height);
  if (detail) {
    const width = strip.width / detail.length;
    detail.forEach((y,i) => {
      ink.fillStyle = "rgba(80,255,218," + y + ")";
      ink.fillRect(i*width,0,width,strip.height);
    });
  }
  if (texture) texture.needsUpdate = true;
  frameDirty = true;
});
