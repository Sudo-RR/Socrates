const $ = (id) => document.getElementById(id);
const status = (t) => ($("status").textContent = t);
function safe(fn) {
  return async () => {
    try {
      await fn();
    } catch (e) {
      status(e.message);
    }
  };
}
async function api(path, data) {
  const r = await fetch(
    "/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok) throw Error(await r.text());
  return r.json();
}
function button(parent, text, fn, active = false) {
  const b = document.createElement("button");
  b.textContent = text;
  b.onclick = safe(fn);
  b.classList.toggle("active", active);
  parent.append(b);
  return b;
}
function field(label, value, fn, options) {
  const l = document.createElement("label");
  l.textContent = label;
  const i = document.createElement(options ? "select" : "input");
  if (options)
    for (const v of options) i.add(new Option(v || "Choose source", v));
  else {
    i.type = "number";
    i.step = "any";
  }
  i.value = value;
  i.onchange = () => {
    if (!options && !Number.isFinite(i.valueAsNumber)) {
      i.value = value;
      return;
    }
    fn(options ? i.value : i.valueAsNumber);
    edit();
  };
  l.append(i);
  $("inspector").append(l);
}
function save(name, data) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
let project,
  selected,
  models,
  revision = 0,
  solid = false,
  trace;
const lib = $("library"),
  graph = $("graph"),
  results = $("results"),
  actions = $("actions"),
  panel = $("inspector");
const layouts = new WeakMap();
function edit() {
  revision++;
  trace = null;
  results.textContent = "Run the current design to generate results.";
  status("Edited · results cleared");
  draw();
}
function draw() {
  for (const el of [lib, graph, actions, panel]) el.replaceChildren();
  $("example").hidden = solid;
  $("signals").classList.toggle("active", !solid);
  $("solid").classList.toggle("active", solid);
  $("title").textContent = solid ? "Feature history · metres" : "Signal graph";
  if (solid) return drawPart();
  const nodes = project.nodes,
    ids = Object.keys(nodes);
  if (!ids.includes(selected)) selected = ids[0];
  for (const [model, m] of Object.entries(models))
    button(lib, "+ " + model + " · " + m.output, () => {
      let i = 1;
      while (Object.hasOwn(nodes, model + i)) i++;
      selected = model + i;
      nodes[selected] = {
        model,
        parameters: Object.fromEntries(
          m.parameters.map((k) => [k, k === "initial" ? 0 : 1]),
        ),
        inputs: Object.fromEntries(Object.keys(m.inputs).map((k) => [k, ""])),
      };
      edit();
    });
  field("Sample period · s", project.dt_s, (v) => (project.dt_s = v));
  field("Intervals", project.steps, (v) => (project.steps = v));
  if (!layouts.has(project)) layouts.set(project, new Map());
  const layout = layouts.get(project);
  const pos = ids.map(
    (id, i) =>
      layout.get(id) ?? [20 + 210 * (i % 3), 30 + 124 * Math.floor(i / 3)],
  );
  const box = document.createElement("div");
  graph.append(box);
  box.style.width = Math.max(630, ...pos.map((p) => p[0] + 170)) + "px";
  box.style.height = Math.max(220, ...pos.map((p) => p[1] + 90)) + "px";
  let paths = "";
  ids.forEach((id, i) => {
    const [x, y] = pos[i],
      n = nodes[id],
      m = models[n.model];
    if (id === selected) {
      panel.append(document.createTextNode(id + " · " + m.output));
      for (const k of m.parameters)
        field(k, n.parameters[k], (v) => (n.parameters[k] = v));
      for (const [k, u] of Object.entries(m.inputs))
        field(k + " · " + u, n.inputs[k], (v) => (n.inputs[k] = v), [
          "",
          ...ids.filter((j) => models[nodes[j].model].output === u),
        ]);
      button(panel, "Remove component", () => {
        delete nodes[id];
        layout.delete(id);
        for (const a of Object.values(nodes))
          for (const k in a.inputs) if (a.inputs[k] === id) a.inputs[k] = "";
        edit();
      });
    }
    for (const src of Object.values(n.inputs)) {
      const from = pos[ids.indexOf(src)];
      if (!from) continue;
      const [a, b] = from;
      paths +=
        a + 210 === x && b === y
          ? '<path d="M' + (a + 148) + " " + (b + 31) + " H" + (x - 3) + '"/>'
          : '<path d="M' +
            (a + 90) +
            " " +
            (b + 62) +
            " v18 H" +
            (x + 54) +
            " V" +
            (b >= y ? y + 65 : y - 3) +
            '"/>';
    }
    const btn = button(
      box,
      id + " · " + m.output,
      () => {
        selected = id;
        draw();
        if (trace) plot();
      },
      id === selected,
    );
    btn.draggable = true;
    btn.ondragstart = (e) => {
      e.dataTransfer.setData("application/x-lab-node", id);
      box.ondragover = (ev) => ev.preventDefault();
      box.ondrop = (ev) => {
        ev.preventDefault();
        if (ev.dataTransfer.getData("application/x-lab-node") !== id) return;
        layout.set(id, [
          Math.max(0, x + ev.clientX - e.clientX),
          Math.max(0, y + ev.clientY - e.clientY),
        ]);
        draw();
      };
    };
    btn.title = n.model + " " + JSON.stringify(n.inputs);
    btn.style.left = x + "px";
    btn.style.top = y + "px";
  });
  box.insertAdjacentHTML(
    "afterbegin",
    '<svg width="100%" height="100%"><defs><marker id="tip" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path fill="#58bfff" d="M0 0L6 3L0 6Z"/></marker></defs><g fill="none" stroke="#58bfff" stroke-width="2" marker-end="url(#tip)">' +
      paths +
      "</g></svg>",
  );
  if (ids.length) button(actions, "Sweep", configureSweep);
  button(actions, "Run simulation", async () => {
    const rev = revision;
    status("Solving…");
    const t = await api("run", project);
    if (rev !== revision) return;
    trace = t;
    plot();
    status("Complete · select a component to inspect its trace");
  });
}
function plot() {
  const a = trace.samples[selected],
    lo = a.reduce((m, x) => Math.min(m, x)),
    hi = a.reduce((m, x) => Math.max(m, x));
  results.textContent =
    selected +
    " · " +
    trace.bindings[selected].output +
    " · range " +
    lo.toPrecision(5) +
    " – " +
    hi.toPrecision(5) +
    " · 0 – " +
    project.steps * project.dt_s +
    " s";
  const pts = a
    .map((v, i) =>
      [
        (600 * i) / (a.length - 1),
        155 - (145 * (v - lo)) / (hi - lo || 1),
      ].join(","),
    )
    .join(" ");
  results.insertAdjacentHTML(
    "beforeend",
    '<svg viewBox="0 0 600 170"><polyline fill="none" stroke="#61cfff" stroke-width="1.6" points="' +
      pts +
      '"/></svg>',
  );
  button(results, "Export trace", () =>
    save("trace.json", JSON.stringify(trace)),
  );
}
const drafts = new Map();
function open(p) {
  if (p.format === "lab.sim/1") {
    if (Object.keys(p.nodes).length > 256) throw Error("Too many nodes");
    for (const [id, n] of Object.entries(p.nodes)) {
      if (
        !/^[\w.-]{1,64}$/.test(id) ||
        !Object.hasOwn(models, n.model) ||
        !n.inputs ||
        !n.parameters
      )
        throw Error("Invalid component");
    }
  } else if (
    p.format !== "lab.part/1" ||
    !Array.isArray(p.features) ||
    p.features.length > 32 ||
    (p.mates !== undefined &&
      (!Array.isArray(p.mates) ||
        p.mates.length > 7 ||
        p.mates.some((m) => !m || !Array.isArray(m.features))))
  )
    throw Error("Unknown project");
  solid = p.format === "lab.part/1";
  project = p;
  drafts.set(p.format, p);
  selected = undefined;
  edit();
}
$("save").onclick = () =>
  save("project.json", JSON.stringify(project, null, 2));
$("load").onclick = () => $("file").click();
$("file").onchange = safe(async () => {
  const f = $("file").files[0];
  $("file").value = "";
  if (f.size > 1048576) throw Error("Project too large");
  open(JSON.parse(await f.text()));
});
$("fresh").onclick = () =>
  open(
    solid
      ? { format: "lab.part/1", features: [], size: 0.005 }
      : { format: "lab.sim/1", nodes: {}, dt_s: 0.01, steps: 100 },
  );
$("example").onchange = safe(async () => open(await api($("example").value)));
$("signals").onclick = safe(async () =>
  open(drafts.get("lab.sim/1") ?? (await api("feedback"))),
);
$("solid").onclick = safe(async () =>
  open(drafts.get("lab.part/1") ?? (await api("part"))),
);
await safe(async () => {
  models = await api("catalog");
  open(await api("feedback"));
  status("Local kernel ready · select a component to edit");
})();
function drawPart() {
  const fs = project.features;
  assemblyControls(fs);
  const step = document.createElement("input");
  step.type = "file";
  step.accept = ".step,.stp";
  const current = project;
  step.onchange = safe(async () => {
    const f = step.files[0];
    if (!f || f.size > 600000) throw Error("Choose a STEP under 600 kB");
    const bytes = new Uint8Array(await f.arrayBuffer());
    if (project !== current || fs.length) return;
    fs.push({
      shape: "step",
      op: "add",
      scale: 0.001,
      data: btoa(Array.from(bytes, (b) => String.fromCharCode(b)).join("")),
    });
    selected = 0;
    edit();
  });
  if (!fs.length) button(lib, "Import STEP", () => step.click());
  if (fs.length && fs.length < 32)
    for (const shape of ["fillet", "chamfer"])
      button(lib, "+ " + shape, () => {
        selected = fs.length;
        fs.push({ shape, op: "finish", size: 0.001 });
        edit();
      });
  selected = Math.min(selected ?? 0, fs.length - 1);
  for (const [shape, d] of Object.entries({
    box: { dx: 0.1, dy: 0.02, dz: 0.02 },
    cylinder: { radius: 0.004, height: 0.04 },
    sphere: { radius: 0.005 },
    extrusion: {
      height: 0.04,
      vertices: [
        [-0.006, -0.006],
        [0.006, -0.006],
        [0.006, 0.006],
        [-0.006, 0.006],
      ],
    },
  })) {
    button(lib, "+ " + shape, () => {
      if (fs.length >= 32) throw Error("32 feature limit");
      selected = fs.length;
      fs.push({
        shape,
        op: fs.length ? "cut" : "add",
        x: fs.length ? 0.05 : 0,
        y: 0.01,
        z: -0.01,
        ...structuredClone(d),
      });
      edit();
    });
  }
  field("Mesh size · m", project.size, (v) => (project.size = v));
  for (const [key, choices] of Object.entries({
    support_axis: ["x", "y", "z"],
    support_side: ["min", "max"],
    load_axis: ["x", "y", "z"],
    distribution: ["nodal", "traction"],
    end: ["fixed", "convection"],
  }))
    field(
      key,
      project.physics?.[key] ?? choices[0],
      (v) => ((project.physics ??= {})[key] = v),
      choices,
    );
  const settings = {
    film_W_m2K: 100,
    young_Pa: 2.1e11,
    poisson: 0.3,
    load_N: 100,
    conductivity_W_mK: 45,
    left_K: 300,
    right_K: 350,
    tolerance: 1e-12,
    iterations: 2000,
  };
  for (const [key, value] of Object.entries(settings))
    field(
      key,
      project.physics?.[key] ?? value,
      (v) => ((project.physics ??= {})[key] = v),
    );
  fs.forEach((f, i) =>
    button(
      graph,
      i + 1 + "  " + f.op + " " + f.shape,
      () => {
        selected = i;
        draw();
      },
      selected === i,
    ),
  );
  const f = fs[selected];
  if (f) {
    if (selected && f.op !== "finish")
      field("Operation", f.op, (v) => (f.op = v), ["add", "cut", "common"]);
    for (const k of Object.keys(f))
      if (k === "scale")
        field("Metres per imported unit", f.scale, (v) => (f.scale = v));
      else if (k !== "data" && k !== "shape" && k !== "op" && k !== "vertices")
        field(k + " · m", f[k], (v) => (f[k] = v));
    if (f.shape === "extrusion") sketch(f.vertices);
    button(panel, "Remove feature", () => {
      fs.splice(selected, 1);
      if (fs.length) fs[0].op = "add";
      edit();
    });
  }
  graph.append(document.createElement("hr"));
  graph.append(
    "Support face uses left_K or a clamp. Opposite face uses right_K (ambient for convection) or the signed load. Select two flat end faces.",
  );
  for (const [mode, title] of Object.entries({
    mesh: "Mesh",
    thermal: "Elmer · heat",
    elastic: "CalculiX · tension",
  })) {
    if (project.mates?.length && mode !== "mesh") continue;
    button(actions, title, async () => {
      const rev = ++revision;
      status("Running " + mode + "…");
      results.replaceChildren();
      const r = await api(mode, project);
      if (revision !== rev) return;
      results.textContent =
        r.nodes +
        " nodes · " +
        r.tetrahedra +
        " tetrahedra · " +
        r.volume_m3.toPrecision(5) +
        " m³";
      view(r);
      if (mode !== "mesh")
        button(results, "Compare finer mesh", async () => {
          const step = ++revision;
          const size = project.size / 1.5;
          status("Refining mesh…");
          const fine = await api(mode, { ...project, size });
          if (step !== revision) return;
          const summary = document.createElement("p");
          const delta = Math.max(
            Math.abs(fine.high - r.high),
            Math.abs(fine.low - r.low),
          );
          summary.textContent =
            r.nodes +
            " → " +
            fine.nodes +
            " nodes · " +
            r.field +
            " · maximum change in extrema " +
            delta.toPrecision(5);
          results.append(summary);
          status(
            "Mesh comparison complete · displayed field remains the original mesh",
          );
        });
      for (const [name, data] of Object.entries(r.files))
        button(results, name, () =>
          save(
            name,
            Uint8Array.from(atob(data), (c) => c.charCodeAt(0)),
          ),
        );
      status(
        "Complete · drag to rotate the VTK surface · full volume in field.vtu",
      );
    });
  }
}
function view(r) {
  const canvas = document.createElement("canvas");
  results.append(canvas);
  const { points, values, faces } = r.surface,
    ctx = canvas.getContext("2d");
  let zoom = 1,
    a = -0.45,
    b = 0.38,
    edges = true;
  const mid = [0, 1, 2].map((i) => {
    let l = Infinity,
      h = -Infinity;
    for (const p of points) {
      l = Math.min(l, p[i]);
      h = Math.max(h, p[i]);
    }
    return (h + l) / 2;
  });
  const coords = points.map((p) => p.map((x, i) => x - mid[i]));
  const radius = coords.reduce((s, p) => Math.max(s, Math.hypot(...p)), 0);
  const color = (v) =>
    "hsl(" + (222 - 191 * v) + " 84% " + (48 + 15 * v) + "%)";
  const colors = faces.map((ids) =>
    color(
      (ids.reduce((s, i) => s + values[i], 0) / 3 - r.low) /
        (r.high - r.low || 1),
    ),
  );
  function render() {
    const w = canvas.clientWidth,
      h = 400,
      k = (Math.min(w, h - 50) * zoom * 0.45) / radius;
    canvas.width = w * 2;
    canvas.height = h * 2;
    ctx.scale(2, 2);
    const P = coords.map(([x, y, z]) => {
      const u = x * Math.sin(a) + y * Math.cos(a);
      return [
        w / 2 + k * (x * Math.cos(a) - y * Math.sin(a)),
        172 + k * (u * Math.sin(b) - z * Math.cos(b)),
        u * Math.cos(b) + z * Math.sin(b),
      ];
    });
    const sorted = faces
      .map(([i, j, l], idx) => [P[i][2] + P[j][2] + P[l][2], idx])
      .sort((x, y) => x[0] - y[0]);
    for (const [, i] of sorted) {
      ctx.beginPath();
      for (const j of faces[i]) ctx.lineTo(P[j][0], P[j][1]);
      ctx.closePath();
      ctx.fillStyle = colors[i];
      ctx.fill();
      ctx.lineWidth = 0.65;
      ctx.strokeStyle = edges ? "#0d1a3299" : colors[i];
      ctx.stroke();
    }
    for (let i = 0; i < 200; i++) {
      ctx.fillStyle = color(i / 199);
      ctx.fillRect(10 + (i * (w - 20)) / 200, 356, w / 200 + 1, 8);
    }
    ctx.fillStyle = "#deebfa";
    ctx.font = "12px monospace";
    ctx.fillText(r.low.toPrecision(4), 10, 384);
    ctx.textAlign = "center";
    ctx.fillText(r.field, w / 2, 384);
    ctx.textAlign = "right";
    ctx.fillText(r.high.toPrecision(4), w - 10, 384);
  }
  for (const [label, factor] of [
    ["Zoom in", 1.25],
    ["Zoom out", 0.8],
    ["Fit", 0],
  ])
    button(results, label, () => {
      zoom = factor ? Math.min(10, Math.max(0.2, zoom * factor)) : 1;
      render();
    });
  canvas.onpointerdown = (e) => canvas.setPointerCapture(e.pointerId);
  canvas.onpointermove = (e) => {
    if (canvas.hasPointerCapture(e.pointerId)) {
      a += e.movementX * 0.01;
      b += e.movementY * 0.01;
      render();
    }
  };
  button(results, "Toggle edges", () => {
    edges = !edges;
    render();
  });
  render();
}

const cases = {
  modelica: [
    "OpenModelica · RC step",
    "Time constant (s)",
    0.25,
    0.05,
    2,
    "Compile a first-order response to a 1 V step.",
  ],
  ngspice: [
    "ngspice · RC step",
    "Time constant (s)",
    0.25,
    0.05,
    2,
    "Drive a 1 kΩ resistor and an initially uncharged capacitor with a 1 V step.",
  ],
  fmi: [
    "FMI · RC step",
    "Time constant (s)",
    0.25,
    0.05,
    2,
    "Generate a local OpenModelica FMI 2.0 co-simulation unit and step it with FMPy.",
  ],
  meep: [
    "Meep · light pulse",
    "Refractive index",
    1,
    1,
    2,
    "Measure the horizontal electric field six length units from a Gaussian source in a uniform dielectric.",
  ],
  foam: [
    "OpenFOAM · cavity",
    "Lid speed (m/s)",
    1,
    0.1,
    1,
    "Measure peak cell speed in a 100 mm square cavity on a 20 × 20 grid.",
  ],
  precice: [
    "preCICE · thermal coupling",
    "Heater power (W)",
    10,
    1,
    20,
    "Two processes exchange power every 0.1 s. The insulated body has a heat capacity of 10 J/K.",
  ],
};
for (const [id, row] of Object.entries(cases))
  $("case").add(new Option(row[0], id));
$("external").onclick = () => $("studies").showModal();
$("closeStudy").onclick = () => $("studies").close();
const report = $("report");
let generation = 0;
$("value").oninput = () => {
  generation++;
  report.replaceChildren();
};
$("case").onchange = () => {
  const [, label, v, min, max, desc] = cases[$("case").value];
  $("quantity").textContent = label;
  Object.assign($("value"), { value: v, min, max });
  $("description").textContent =
    desc + " Range " + min + " – " + max + ". Requires the local engine.";
  $("value").oninput();
};
$("case").onchange();
$("solve").onclick = async () => {
  const engine = $("case").value,
    value = $("value").valueAsNumber,
    rev = ++generation;
  if (!Number.isFinite(value) || !$("value").reportValidity()) return;
  report.textContent = "Running…";
  $("solve").disabled = true;
  try {
    const data = await api("study", { engine, value });
    if (rev !== generation) return;
    const a = data.samples,
      x = a.at(-1)[0],
      lo = Math.min(0, ...a.map((r) => r[1])),
      hi = Math.max(...a.map((r) => r[1]));
    const points = a
      .map(([t, v]) =>
        [16 + (568 * t) / x, 169 - (151 * (v - lo)) / (hi - lo || 1)].join(","),
      )
      .join(" ");
    report.textContent =
      "Range " +
      lo.toPrecision(5) +
      " – " +
      hi.toPrecision(5) +
      " " +
      data.unit +
      " · 0 – " +
      x +
      " " +
      data.axis;
    report.insertAdjacentHTML(
      "beforeend",
      '<svg viewBox="0 0 600 188"><polyline fill="none" stroke="#61cfff" stroke-width="1.8" points="' +
        points +
        '"/></svg>',
    );
    if (["modelica", "ngspice", "fmi"].includes(engine)) {
      const err = Math.max(
        ...a.map(([t, v]) => Math.abs(v - 1 + Math.exp(-t / value))),
      );
      report.append(
        "Peak absolute error against analytical RC response " +
          err.toExponential(3) +
          " V ",
      );
    }
    button(report, "Export study", () =>
      save(engine + ".json", JSON.stringify(data, null, 2)),
    );
  } catch (e) {
    if (rev === generation) report.textContent = e.message;
  } finally {
    $("solve").disabled = false;
  }
};

const main = document.querySelector("main");
$("dock").onclick = () => main.classList.toggle("reverse");
$("focusMode").onclick = () => main.classList.toggle("focus");
const prefix = "lab.workspace.v1.";
function listProjects() {
  $("copies").replaceChildren();
  for (const key of Object.keys(localStorage)
    .filter((k) => k.startsWith(prefix))
    .sort()) {
    const row = document.createElement("div");
    $("copies").append(row);
    button(row, key.slice(prefix.length), () => {
      const data = JSON.parse(localStorage.getItem(key));
      layouts.set(
        data.project,
        new Map(
          data.positions.filter(
            ([, p]) =>
              Array.isArray(p) &&
              p.length === 2 &&
              p.every((x) => Number.isFinite(x) && x >= 0 && x < 1e5),
          ),
        ),
      );
      open(data.project);
      $("projects").close();
    });
    button(row, "Delete", () => {
      if (confirm("Delete this local copy?")) {
        localStorage.removeItem(key);
        listProjects();
      }
    });
  }
}
$("workspace").onclick = safe(() => {
  listProjects();
  $("projects").showModal();
});
$("snapshot").onclick = () => {
  const name = $("projectName").value.trim();
  if (!name) return $("projectName").focus();
  const key = prefix + name;
  if (localStorage.getItem(key) && !confirm("Replace this local copy?")) return;
  try {
    localStorage.setItem(
      key,
      JSON.stringify({
        project,
        positions: Array.from(layouts.get(project) ?? []),
      }),
    );
    listProjects();
  } catch (e) {
    alert(e.message);
  }
};
function configureSweep() {
  $("method").value = "grid";
  $("method").onchange = () => {
    $("pairFields").hidden = $("method").value !== "pairs";
    const grid = $("gridValues");
    const values = grid.value.split(",");
    if ($("method").value === "bisect" && values.length > 2)
      grid.value = [values[0], values.at(-1)].join(",");
  };
  const axis = $("axis"),
    probe = $("probe"),
    out = $("ranking");
  axis.replaceChildren();
  probe.replaceChildren();
  out.replaceChildren();
  for (const [id, n] of Object.entries(project.nodes)) {
    probe.add(new Option(id + " · " + models[n.model].output, id));
    for (const k of models[n.model].parameters)
      axis.add(new Option(id + " · " + k, JSON.stringify([id, k])));
  }
  probe.value = selected;
  axis.onchange = () => {
    const [id, k] = JSON.parse(axis.value),
      x = project.nodes[id].parameters[k];
    $("gridValues").value = x
      ? [0.8 * x, x, 1.2 * x].join(", ")
      : "0, 0.1, 0.2";
  };
  const axisB = $("axisB");
  axisB.replaceChildren(...Array.from(axis.options, (o) => o.cloneNode(true)));
  axisB.onchange = () => {
    const [id, k] = JSON.parse(axisB.value),
      x = project.nodes[id].parameters[k];
    $("valuesB").value = x ? [0.8 * x, x, 1.2 * x].join(", ") : "0, 0.1, 0.2";
  };
  const updateAxis = axis.onchange;
  axis.onchange = () => {
    updateAxis();
    if (axisB.value === axis.value && axisB.length > 1)
      axisB.selectedIndex = (axis.selectedIndex + 1) % axisB.length;
    axisB.onchange();
    $("method").onchange();
  };
  axis.onchange();
  $("design").showModal();
}
let generationSweep = 0;
$("design").oninput = () => {
  generationSweep++;
  $("ranking").replaceChildren();
};
$("design").onclose = () => generationSweep++;
$("evaluate").onclick = async () => {
  const rev = ++generationSweep,
    out = $("ranking");
  out.textContent = "Sampling two time steps…";
  try {
    const [node, parameter] = JSON.parse($("axis").value);
    const values = $("gridValues")
      .value.split(",")
      .map((v) => (v.trim() ? Number(v) : NaN));
    let second;
    if ($("method").value === "pairs") {
      const [node, parameter] = JSON.parse($("axisB").value);
      second = {
        node,
        parameter,
        values: $("valuesB")
          .value.split(",")
          .map((v) => (v.trim() ? Number(v) : NaN)),
      };
    }
    const data = await api("sweep", {
      second,
      format: "lab.sweep/1",
      project,
      node,
      parameter,
      values,
      probe: $("probe").value,
      target: $("goal").valueAsNumber,
      method: $("method").value,
      hypothesis: $("claim").value,
      margin: $("margin").valueAsNumber,
      tolerance: $("band").valueAsNumber,
    });
    if (rev !== generationSweep) return;
    out.textContent =
      "Closest setting " +
      data.best.value +
      (second ? " / " + data.best.second : "") +
      " · " +
      (data.best.accepted ? "within tolerance" : "target missed") +
      " · " +
      data.unit +
      " · " +
      data.stop;
    const table = document.createElement("table");
    table.innerHTML =
      "<thead><tr><th>Setting</th><th>Final</th><th>Step Δ</th><th>Slope</th><th>In band</th></tr></thead>";
    if (second) table.querySelector("th").textContent = "Setting A / B";
    for (const r of data.rows) {
      const row = table.insertRow();
      for (const x of [
        second ? r.value + " / " + r.second : r.value,
        r.final,
        r.step_delta,
        r.secant,
        r.accepted ? "Yes" : "No",
      ])
        row.insertCell().textContent =
          typeof x === "number" ? x.toPrecision(5) : (x ?? "—");
    }
    out.append(
      table,
      "Step Δ compares dt and dt/2 at fixed duration. Slope uses adjacent settings. ",
    );
    if (data.hypothesis) {
      const h = data.hypothesis;
      const summary = document.createElement("p");
      summary.textContent =
        "Sampled trend · " +
        h.verdict +
        " · " +
        h.checks.length +
        " intervals. Both time steps tested.";
      out.append(summary);
      for (const c of h.checks.filter((c) => c.verdict !== "supported")) {
        const line = document.createElement("p");
        line.textContent =
          c.verdict +
          " · A " +
          c.interval.join(" → ") +
          (c.second == null ? "" : " · B " + c.second) +
          " · changes " +
          c.coarse_delta.toPrecision(5) +
          " / " +
          c.refined_delta.toPrecision(5) +
          " " +
          data.unit;
        out.append(line);
      }
    }
    button(out, "Export evidence", () =>
      save("sweep.json", JSON.stringify(data, null, 2)),
    );
    button(out, "Apply closest", () => {
      project.nodes[node].parameters[parameter] = data.best.value;
      if (second)
        project.nodes[second.node].parameters[second.parameter] =
          data.best.second;
      edit();
      $("design").close();
    });
  } catch (e) {
    if (rev === generationSweep) out.textContent = e.message;
  }
};

const parts = [
  { kind: "V", a: 1, b: 0, value: 1 },
  { kind: "R", a: 1, b: 2, value: 1000 },
  { kind: "C", a: 2, b: 0, value: 0.001 },
];
const wave = $("wave");
let acquisition = 0;
function clearScope() {
  acquisition++;
  wave.replaceChildren();
}
$("circuit").oninput = () => {
  clearScope();
  schematic();
};
$("circuits").onclick = () => {
  $("circuit").showModal();
  drawCircuit();
};
function drawCircuit() {
  schematic();
  clearScope();
  const elements = $("elements");
  elements.replaceChildren();
  parts.forEach((part, i) => {
    const row = document.createElement("div");
    elements.append(row);
    const name = part.kind + (i + 1);
    row.textContent =
      name +
      "  " +
      {
        V: "─⊕─",
        L: "coil",
        Q: "NPN",
        D: "diode",
        S: "sine",
        R: "─▭─",
        C: "─┤├─",
      }[part.kind];
    for (const key of [
      "a",
      "b",
      "value",
      ...(part.kind === "Q" ? ["base"] : part.kind === "S" ? ["hz"] : []),
    ]) {
      const l = document.createElement("label"),
        input = document.createElement("input");
      l.textContent =
        key === "value"
          ? {
              V: "V",
              C: "F",
              R: "Ω",
              L: "H",
              D: "Area",
              Q: "Area",
              S: "V peak",
            }[part.kind]
          : key.toUpperCase();
      input.type = "number";
      input.step = key === "value" ? "any" : "1";
      input.setAttribute("aria-label", name + " " + key);
      input.value = part[key];
      input.oninput = () => (part[key] = input.valueAsNumber);
      l.append(input);
      row.append(l);
    }
    button(row, "Remove", () => {
      parts.splice(i, 1);
      drawCircuit();
    });
  });
}
for (const [kind, value] of Object.entries({
  V: 1,
  R: 1000,
  C: 0.001,
  L: 0.01,
  D: 1,
  Q: 1,
  S: 1,
}))
  button($("addPart"), "+ " + kind, () => {
    if (parts.length < 32) {
      parts.push({
        kind,
        value,
        a: 1,
        b: 0,
        ...(kind === "Q" ? { base: 2 } : kind === "S" ? { hz: 10 } : {}),
      });
      drawCircuit();
    }
  });
$("acquire").onclick = async () => {
  const token = ++acquisition;
  wave.textContent = "Running ngspice…";
  try {
    const data = await api("circuit", {
      format: "lab.circuit/1",
      parts,
      probe: $("channel").valueAsNumber,
      seconds: $("duration").valueAsNumber,
    });
    if (token !== acquisition) return;
    const values = data.samples.map((p) => p[1]),
      lo = Math.min(...values),
      hi = Math.max(...values);
    const points = data.samples
      .map(([t, v]) =>
        [
          (600 * t) / data.spec.seconds,
          158 - (146 * (v - lo)) / (hi - lo || 1),
        ].join(","),
      )
      .join(" ");
    wave.textContent =
      "Final " +
      values.at(-1).toFixed(5) +
      " V · range " +
      lo.toPrecision(4) +
      " to " +
      hi.toPrecision(4) +
      " V";
    wave.insertAdjacentHTML(
      "beforeend",
      '<svg viewBox="0 0 600 170"><polyline stroke="#61cfff" fill="none" stroke-width="2" points="' +
        points +
        '"/></svg>',
    );
    const cursor = document.createElement("input"),
      reading = document.createElement("output");
    cursor.type = "range";
    cursor.min = 0;
    cursor.max = values.length - 1;
    cursor.value = 0;
    cursor.setAttribute("aria-label", "Scope sample");
    cursor.oninput = () => {
      const [t, v] = data.samples[cursor.value];
      reading.textContent =
        t.toPrecision(5) + " s · " + v.toPrecision(6) + " V";
    };
    cursor.oninput();
    wave.append(cursor, reading);
    const coefficient = document.createElement("input"),
      label = document.createElement("label");
    label.textContent = "Feedback coefficient · 1/K (blank disables)";
    coefficient.type = "number";
    coefficient.step = "any";
    label.append(coefficient);
    wave.append(label);
    coefficient.oninput = (e) => e.stopPropagation();
    button(wave, "Heat grounded load", async () => {
      const line = document.createElement("p");
      wave.append(line);
      line.textContent = "Transferring power…";
      try {
        const coupled = await api(
          "electrothermal",
          coefficient.value === ""
            ? data.spec
            : { ...data.spec, alpha_per_K: coefficient.valueAsNumber },
        );
        line.textContent =
          "Temperature rise " +
          coupled.rise_K.toPrecision(6) +
          " K " +
          (coupled.iterations
            ? coupled.iterations.length +
              " iterations · " +
              coupled.resistance_ohm.toPrecision(7) +
              " Ω "
            : "");
        button(line, "Export coupled run", () =>
          save("coupled.json", JSON.stringify(coupled)),
        );
      } catch (e) {
        line.textContent = e.message;
      }
    });
    button(wave, "Export acquisition", () =>
      save("scope.json", JSON.stringify(data)),
    );
  } catch (e) {
    if (token === acquisition) wave.textContent = e.message;
  }
};

// Nets are horizontal buses. Each branch occupies its own column.
function schematic() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const nets = [...new Set(parts.flatMap((p) => [p.a, p.b]))].sort(
    (a, b) => b - a,
  );
  const w = Math.max(340, 100 * parts.length + 60),
    h = Math.max(70, 100 * nets.length);
  svg.setAttribute("width", w);
  svg.setAttribute("height", h);
  function shape(tag, attrs, label = "") {
    const el = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    el.textContent = label;
    svg.append(el);
  }
  const y = (n) => 40 + 100 * nets.indexOf(n);
  for (const n of nets) {
    shape(
      "text",
      { x: 5, y: y(n) + 5, fill: "#94c9ed" },
      n === 0 ? "GND" : String(n),
    );
    shape("path", { d: "M45 " + y(n) + " H" + (w - 10), stroke: "#467da3" });
  }
  parts.forEach(({ kind, a, b }, i) => {
    const x = 85 + i * 100,
      m = y(a) + Math.sign(y(b) - y(a)) * 50;
    if (!Number.isInteger(a) || !Number.isInteger(b) || a === b) return;
    shape("path", {
      d:
        "M" +
        x +
        " " +
        Math.min(y(a), y(b)) +
        " V" +
        (m - 16) +
        " M" +
        x +
        " " +
        (m + 16) +
        " V" +
        Math.max(y(a), y(b)),
      stroke: "#82dcff",
      fill: "none",
    });
    for (const n of [a, b])
      shape("circle", { cx: x, cy: y(n), r: 4, fill: "#82dcff" });
    shape("path", {
      transform:
        "translate(" +
        x +
        " " +
        m +
        ") scale(1 " +
        (y(a) < y(b) ? 1 : -1) +
        ")",
      d: {
        L: "M0 -16 q14 4 0 8 q14 4 0 8 q14 4 0 8 q14 4 0 8",
        D: "M0 -16V-8 H-8 L0 8 L8 -8 H0 M-8 8H8 M0 8V16",
        S: "M0 -16a16 16 0 1 0 0 32a16 16 0 1 0 0 -32 M-10 0q5 -12 10 0t10 0",
        Q: "M0 -16L-8 -6V6L0 16 M-8 0H-22",
        C: "M0 -16V-4 M-12 -4H12 M-12 4H12 M0 4V16",
        R: "M0 -16l-7 4 14 6 -14 6 14 6 -14 6 7 4",
        V: "M0 -16a16 16 0 1 0 0 32a16 16 0 1 0 0 -32",
      }[kind],
      fill: "none",
      stroke: "#b9e7ff",
      "stroke-width": 2,
    });
    if (kind === "Q")
      shape(
        "text",
        { x: x - 40, y: m - 4, fill: "white" },
        "B" + parts[i].base,
      );
    if (kind === "V")
      shape(
        "text",
        { x: x - 5, y: m + (y(a) < y(b) ? -2 : 12), fill: "white" },
        "+",
      );
    shape("text", { x: x + 21, y: m + 5, fill: "white" }, kind + (i + 1));
  });
  $("schematic").replaceChildren(svg);
}

// The contract binary checks all connections again before orchestration.
const components = {
  voltage_source: [null, "voltage", { voltage: 5 }],
  voltage_schedule: [
    null,
    "voltage",
    { volts: [0, 5, 0, 5, 0, 5, 0, 5, 0, 5] },
  ],
  rc_response: ["drive", "voltage", { tau: 0.25 }, ["voltage_source"]],
  heater: [null, "power", { power: 10 }],
  resistive_heater: [
    "voltage",
    "power",
    { resistance: 2.5 },
    ["voltage_source"],
  ],
  scheduled_heater: [
    "voltage",
    "power",
    { resistance: 2.5 },
    ["voltage_schedule"],
  ],
  scheduled_body: ["power", "rise", {}, ["scheduled_heater", "rms_heater"]],
  thermal_body: ["power", "rise", {}, ["heater", "resistive_heater"]],
  rms_heater: ["drive", "power", { resistance: 5 }, ["rc_response"]],
  expanding_mirror: [
    "rise",
    "motion",
    { m_per_K: 2.3e-6 },
    ["thermal_body", "scheduled_body"],
  ],
  fringe_detector: [
    "motion",
    "fraction",
    { wavelength_nm: 532 },
    ["expanding_mirror"],
  ],
  temperature_probe: ["rise", null, {}, ["thermal_body", "scheduled_body"]],
};
const basket = $("component"),
  evidence = $("evidence");
for (const k of Object.keys(components)) basket.add(new Option(k, k));
let plan = [],
  runId = 0;
function invalidate() {
  runId++;
  evidence.replaceChildren();
}
function addBlock(kind) {
  let i = 1;
  while (plan.some((p) => p.id === "n" + i)) i++;
  const allowed = components[kind][3];
  plan.push({
    id: "n" + i,
    kind,
    params: structuredClone(components[kind][2]),
    source: plan.findLast((p) => allowed?.includes(p.kind))?.id ?? "",
  });
}
["voltage_source", "rc_response"].forEach(addBlock);
function documentSpec() {
  const nodes = {},
    parameters = {},
    edges = [];
  for (const p of plan) {
    nodes[p.id] = { component: p.kind };
    parameters[p.id] = p.params;
    const input = components[p.kind][0];
    if (input) {
      const src = plan.find((q) => q.id === p.source);
      if (!src) throw Error("Connect " + p.id);
      edges.push({
        from: src.id,
        output: components[src.kind][1],
        to: p.id,
        input,
      });
    }
  }
  return { graph: { format: "lab.experiment/1", nodes, edges }, parameters };
}
function drawPlan() {
  invalidate();
  $("plan").replaceChildren();
  for (const block of plan) {
    const row = document.createElement("fieldset"),
      legend = document.createElement("legend");
    legend.textContent = block.id + " · " + block.kind;
    row.append(legend);
    $("plan").append(row);
    const [port, , defaults, allowed] = components[block.kind];
    if (port) {
      const source = document.createElement("select");
      source.setAttribute("aria-label", block.id + " " + port);
      source.add(new Option("Connect " + port, ""));
      for (const q of plan.filter((q) => allowed.includes(q.kind)))
        source.add(new Option(q.id + " · " + q.kind, q.id));
      source.value = block.source;
      source.onchange = () => {
        block.source = source.value;
        invalidate();
      };
      row.append(source);
    }
    for (const key of Object.keys(defaults)) {
      const label = document.createElement("label"),
        field = document.createElement("input");
      label.textContent = {
        voltage: "DC voltage · V",
        m_per_K: "Expansion · m/K",
        wavelength_nm: "Wavelength · nm",
        tau: "Time constant · s",
        volts: "10 samples · V",
        power: "Power · W",
        resistance: "Resistance · Ω",
      }[key];
      if (key !== "volts") {
        field.type = "number";
        field.step = "any";
      }
      field.value = block.params[key];
      field.oninput = () => {
        block.params[key] =
          key === "volts"
            ? field.value.split(",").map((x) => (x.trim() ? Number(x) : null))
            : field.valueAsNumber;
        invalidate();
      };
      label.append(field);
      row.append(label);
    }
    button(row, "Remove", () => {
      plan = plan.filter((p) => p !== block);
      for (const p of plan) if (p.source === block.id) p.source = "";
      drawPlan();
    });
  }
}
$("compose").onclick = () => {
  drawPlan();
  $("experiment").showModal();
};
$("insert").onclick = () => {
  if (plan.length < 16) {
    addBlock(basket.value);
    drawPlan();
  }
};
$("newPlan").onclick = () => {
  plan = [];
  drawPlan();
};
$("exportPlan").onclick = () => {
  try {
    save("experiment.json", JSON.stringify(documentSpec(), null, 2));
  } catch (e) {
    evidence.textContent = e.message;
  }
};
$("importPlan").onchange = async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  try {
    if (!file || file.size > 1048576) throw Error("Choose a plan under 1 MiB");
    const spec = JSON.parse(await file.text()),
      { graph, parameters } = spec;
    if (
      graph.format !== "lab.experiment/1" ||
      Object.keys(graph.nodes).length > 16 ||
      !Array.isArray(graph.edges)
    )
      throw Error("Unknown plan");
    const next = Object.entries(graph.nodes).map(
      ([id, { component: kind }]) => {
        if (
          !/^[\w.-]{1,64}$/.test(id) ||
          id === "__proto__" ||
          !Object.hasOwn(components, kind) ||
          !Object.hasOwn(parameters, id)
        )
          throw Error("Invalid block");
        const params = parameters[id];
        if (
          !params ||
          Object.keys(params).sort().join() !==
            Object.keys(components[kind][2]).sort().join()
        )
          throw Error("Check parameters");
        return {
          id,
          kind,
          params,
          source: graph.edges.find((edge) => edge.to === id)?.from ?? "",
        };
      },
    );
    const previous = plan;
    plan = next;
    try {
      const edges = documentSpec().graph.edges;
      if (
        edges.length !== graph.edges.length ||
        edges.some(
          (a) =>
            !graph.edges.some((b) =>
              Object.keys(a).every((k) => a[k] === b[k]),
            ),
        )
      )
        throw Error("Invalid wiring");
      drawPlan();
    } catch (e) {
      plan = previous;
      drawPlan();
      throw e;
    }
  } catch (e) {
    evidence.textContent = e.message;
  }
};
$("executePlan").onclick = async () => {
  const id = ++runId;
  evidence.textContent = "Checking the graph and running solvers…";
  try {
    const spec = documentSpec(),
      result = await api("experiment", spec);
    if (id !== runId) return;
    evidence.textContent = "Execution order · " + result.order.join(" → ");
    for (const [name, trace] of Object.entries(result.traces)) {
      const line = document.createElement("p");
      line.textContent =
        name +
        " · " +
        trace.engine +
        " · " +
        trace.samples.at(-1)[1].toPrecision(6) +
        " " +
        trace.unit;
      evidence.append(line);
    }
    button(evidence, "Export run", () =>
      save("run.json", JSON.stringify({ spec, result }, null, 2)),
    );
  } catch (e) {
    if (id === runId) evidence.textContent = e.message;
  }
};

function sketch(vertices) {
  const canvas = document.createElement("canvas");
  canvas.width = 540;
  canvas.height = 320;
  canvas.style.cssText =
    "display:block;width:100%;max-width:540px;height:auto;touch-action:none;cursor:crosshair";
  graph.append(
    canvas,
    "XY profile · drag corners, click to append · 1 mm snap",
  );
  const ctx = canvas.getContext("2d");
  const scale =
    Math.min(
      5,
      135 / Math.max(...vertices.flat().map((v) => Math.abs(v * 1000))),
    ) * 1000;
  const point = ([x, y]) => [270 + x * scale, 160 - y * scale];
  function render() {
    ctx.fillStyle = "#071220";
    ctx.fillRect(0, 0, 540, 320);
    ctx.strokeStyle = "#284460";
    ctx.beginPath();
    ctx.moveTo(270, 0);
    ctx.lineTo(270, 320);
    ctx.moveTo(0, 160);
    ctx.lineTo(540, 160);
    ctx.stroke();
    ctx.beginPath();
    vertices.forEach((v) => ctx.lineTo(...point(v)));
    ctx.closePath();
    ctx.fillStyle = "#285d8380";
    ctx.fill();
    ctx.strokeStyle = "#61cfff";
    ctx.stroke();
    ctx.fillStyle = "#deebfa";
    vertices.forEach((v, i) => {
      const [x, y] = point(v);
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillText(i + 1, x + 7, y - 6);
    });
  }
  const pixel = (e) => [
    (e.offsetX * 540) / canvas.clientWidth,
    (e.offsetY * 320) / canvas.clientHeight,
  ];
  let index;
  canvas.onpointerdown = (e) => {
    const [x, y] = pixel(e);
    index = vertices.findIndex((v) => {
      const [a, b] = point(v);
      return Math.hypot(a - x, b - y) < 10;
    });
    if (index < 0) {
      if (vertices.length >= 48) return;
      index = vertices.length;
    }
    canvas.setPointerCapture(e.pointerId);
    canvas.onpointermove(e);
  };
  canvas.onpointermove = (e) => {
    if (!canvas.hasPointerCapture(e.pointerId)) return;
    const [x, y] = pixel(e);
    vertices[index] = [x - 270, 160 - y].map(
      (d) => Math.round((d * 1000) / scale) / 1000,
    );
    revision++;
    results.replaceChildren();
    render();
  };
  canvas.onlostpointercapture = () => edit();
  render();
  vertices.forEach((v, i) => {
    for (const [j, k] of ["X", "Y"].entries())
      field(i + 1 + " · " + k + " (m)", v[j], (n) => (v[j] = n));
    if (vertices.length > 3)
      button(panel, "Remove corner " + (i + 1), () => {
        vertices.splice(i, 1);
        edit();
      });
  });
}

function assemblyControls(fs) {
  function attach(features) {
    if (
      !fs.length ||
      !Array.isArray(features) ||
      !features.length ||
      features.length > 32
    )
      throw Error("Create a base and select a single solid");
    if (project.mates?.length >= 7) throw Error("Maximum eight bodies");
    (project.mates ??= []).push({
      axis: "x",
      gap: 0.01,
      features: structuredClone(features),
    });
    edit();
  }
  button(lib, "Duplicate body", () => attach(fs));
  const file = document.createElement("input");
  file.type = "file";
  file.accept = ".json";
  const original = project;
  file.onchange = safe(async () => {
    const f = file.files[0];
    if (!f || f.size > 1048576) throw Error("Choose a part under 1 MiB");
    const part = JSON.parse(await f.text());
    if (
      project !== original ||
      part.format !== "lab.part/1" ||
      part.mates?.length
    )
      throw Error("Select a single lab.part/1 solid");
    attach(part.features);
  });
  button(lib, "Attach part", () => file.click());
  if (!project.mates?.length) return;
  graph.append(
    "Assembly · mesh only. Each body follows the previous one with aligned transverse centres.",
  );
  project.mates.forEach((mate, i) => {
    field("Body " + (i + 2) + " · axis", mate.axis, (v) => (mate.axis = v), [
      "x",
      "y",
      "z",
    ]);
    field("Rotation axis", mate.spin ?? "z", (v) => (mate.spin = v), [
      "x",
      "y",
      "z",
    ]);
    field("Rotation · deg", mate.angle_deg ?? 0, (v) => (mate.angle_deg = v));
    field("Gap " + (i + 2) + " · m", mate.gap, (v) => (mate.gap = v));
    button(panel, "Detach body " + (i + 2), () => {
      project.mates.splice(i, 1);
      edit();
    });
  });
}

button($("addPart"), "AC response", async () => {
  const token = ++acquisition;
  wave.textContent = "Sweeping 1 Hz to 1 MHz…";
  try {
    const result = await api("circuit", {
      format: "lab.circuit/1",
      analysis: "ac",
      parts,
      probe: $("channel").valueAsNumber,
      seconds: 1,
    });
    if (token !== acquisition) return;
    const max = Math.max(...result.samples.map((p) => p[1]));
    const pts = result.samples
      .map(([f, v]) =>
        [100 * Math.log10(f), 150 - (140 * v) / (max || 1)].join(","),
      )
      .join(" ");
    wave.textContent =
      "1 Hz – 1 MHz · logarithmic frequency · peak " +
      max.toPrecision(5) +
      " V";
    wave.insertAdjacentHTML(
      "beforeend",
      '<svg viewBox="0 0 600 170"><polyline stroke="#61cfff" fill="none" points="' +
        pts +
        '"/></svg>',
    );
    button(wave, "Export frequency response", () =>
      save("response.json", JSON.stringify(result)),
    );
  } catch (e) {
    if (token === acquisition) wave.textContent = e.message;
  }
});

const discoveryResult = $("discoveryResult");
$("discover").onclick = () => $("discovery").showModal();
$("closeDiscovery").onclick = () => $("discovery").close();
$("discoverForm").oninput = () => discoveryResult.replaceChildren();
$("discoverForm").onsubmit = async (event) => {
  event.preventDefault();
  const request = {
    budget: $("budget").valueAsNumber,
    sigma: $("sigma").valueAsNumber,
    seed: $("noiseSeed").valueAsNumber,
  };
  const controls = Array.from(event.target.elements);
  controls.forEach((c) => (c.disabled = true));
  discoveryResult.textContent =
    "Selecting voltages and running ngspice and preCICE…";
  try {
    const data = await api("discovery", request);
    const final = data.history.at(-1);
    discoveryResult.textContent =
      data.leader +
      " · " +
      data.verdict +
      " · " +
      data.history.length +
      " training runs · " +
      data.stop;
    const grid = document.createElement("table");
    grid.style.cssText =
      "width:100%;text-align:right;font:12px monospace;line-height:2";
    const addRow = (items, tag = "td") => {
      const row = grid.insertRow();
      for (const value of items) {
        const cell = document.createElement(tag);
        cell.textContent = value;
        row.append(cell);
      }
    };
    const laws = Object.keys(final.posterior);
    addRow(["V", "Reading", ...laws], "th");
    for (const step of data.history)
      addRow([
        step.volts,
        step.observed.toFixed(4),
        ...laws.map((k) => (step.posterior[k] * 100).toFixed(1) + "%"),
      ]);
    const scroll = document.createElement("div");
    scroll.style.overflow = "auto";
    scroll.append(grid);
    discoveryResult.append(
      scroll,
      "Probabilities assume the listed models and specified noise. Held-out readings never update the model.",
    );
    for (const test of data.holdout) {
      const line = document.createElement("p");
      line.textContent =
        test.volts +
        " V · predicted " +
        test.predicted.toFixed(4) +
        " ± " +
        test.predictive_sd.toFixed(4) +
        " (1 SD) · observed " +
        test.observed.toFixed(4) +
        " · error " +
        test.standardized_error.toFixed(2) +
        " SD";
      discoveryResult.append(line);
    }
    button(discoveryResult, "Export discovery", () =>
      save("discovery.json", JSON.stringify(data, null, 2)),
    );
  } catch (error) {
    discoveryResult.textContent = error.message;
  } finally {
    controls.forEach((c) => (c.disabled = false));
  }
};
