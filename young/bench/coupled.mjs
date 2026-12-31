import lemmas from "./Interferometer.lean";
import { actions } from "./control.mjs";
import {
  initial,
  groups,
  evaluate,
  project,
  parse,
  packet,
} from "./assurance.mjs";
import { solidView } from "./solid-view.mjs";
const $ = (id) => document.getElementById(id);
function add(host, tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  host.append(node);
  return node;
}
function button(host, value, fn) {
  const b = add(host, "button", value);
  b.type = "button";
  b.onclick = fn;
  return b;
}
function save(filename, content) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([
      typeof content === "string" ? content : JSON.stringify(content, null, 2),
    ]),
  );
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function chart(canvas, ys, index = -1) {
  const c = canvas.getContext("2d"),
    w = canvas.width,
    h = canvas.height;
  c.clearRect(0, 0, w, h);
  const strip = index < 0,
    top = strip ? 110 : 8;
  const lo = strip ? 0 : Math.min(...ys),
    hi = strip ? 1 : Math.max(...ys);
  c.strokeStyle = "#1d3753";
  c.lineWidth = 1.5;
  for (let x = 0; x < w; x += w / 12) c.strokeRect(x, top, w / 12, h - top);
  for (let i = 0; i < 4; i++)
    c.strokeRect(0, top + (i * (h - top)) / 4, w, (h - top) / 4);
  c.beginPath();
  ys.forEach((v, i) => {
    const x = (i * w) / (ys.length - 1);
    c.lineTo(x, h - 7 - ((v - lo) * (h - top - 15)) / (hi - lo || 1));
    if (strip) {
      c.fillStyle = "rgba(64,169,255," + Math.sqrt(v) + ")";
      c.fillRect(x, 0, w / ys.length + 1, 96);
    }
  });
  c.lineWidth = 3;
  c.strokeStyle = "#65d6ff";
  c.stroke();
  if (!strip) {
    c.fillStyle = "#ffc772";
    c.fillRect((w * index) / (ys.length - 1), 0, 3, h);
    c.font = "21px PlexMono";
    c.fillStyle = "#bedfff";
    c.fillText(hi.toFixed(2), 7, 26);
    c.fillText(lo.toFixed(2), 7, h - 10);
  }
}
const hints = {
  CAD: "Edit the constrained profile. The 3D view shows a normalized support, with axial slices coloured by temperature. Save design for the local STEP bridge.",
  Thermal:
    "One-dimensional conduction with a heater on the free tip. Fixed base and distributed sink share an ambient temperature. Mesh comparison uses steady full power.",
  Control:
    "Click a feedback block to change the controller or sensor. The tip trip latches until the next simulation. This preview cannot actuate equipment.",
  Optics:
    "An ideal splitter and two return mirrors feed separated rectangular pupils. The focal plane shows far-field diffraction. Move one mirror by thermal expansion plus the bias.",
};
export function coupled() {
  let d = initial,
    result,
    active = "CAD",
    view,
    timer,
    wire = false,
    revision = 0,
    review,
    dirty = false;
  try {
    view = solidView($("cScene"));
  } catch {
    $("cScene").textContent =
      "WebGL unavailable · See the section and field data.";
    $("cMesh").disabled = $("cFit").disabled = true;
  }
  const build = $("studio").dataset.build;
  const display = (id, v) => ($(id).textContent = v);
  function dialog(title, content) {
    display("cHeading", title);
    display("cText", content);
    $("cDialog").showModal();
  }
  function stop() {
    clearInterval(timer);
    timer = null;
    display("cPlay", "Play");
  }
  function setDirty(flag) {
    dirty = flag;
    for (const k of ["cSave", "cRequest", "cCsv"]) $(k).disabled = flag;
    display(
      "cError",
      flag ? "Unapplied edits · plots show the last completed study." : "",
    );
  }
  function edit(key) {
    active = key;
    for (const b of $("cTabs").children)
      b.setAttribute("aria-pressed", b.textContent === key);
    display(
      "cTitle",
      {
        CAD: "Constrained sketch",
        Thermal: "Heat transfer",
        Control: "Sampled controller",
        Optics: "Interferometer",
      }[key],
    );
    display("cHint", hints[key]);
    const form = $("cForm");
    form.replaceChildren();
    for (const [id, [label, min, max, step]] of Object.entries(groups[key])) {
      const l = add(form, "label", label);
      const choices = Array.isArray(min),
        field = add(l, choices ? "select" : "input", "");
      if (choices) {
        for (const option of min) add(field, "option", option);
      } else
        Object.assign(field, {
          type: "number",
          min,
          max,
          step,
          required: true,
        });
      field.name = id;
      field.value = d[id];
    }
    add(form, "button", "Recompute study");
    button(form, "Discard edits", () => {
      setDirty(false);
      edit(key);
    });
  }
  function guard(fn) {
    try {
      if (dirty) throw Error("Recompute or discard your edits first.");
      fn();
    } catch (e) {
      display("cError", e.message);
    }
  }
  for (const key of Object.keys(groups))
    button($("cTabs"), key, () => guard(() => edit(key)));
  $("cForm").oninput = () => setDirty(true);
  $("cForm").onsubmit = (e) => {
    e.preventDefault();
    const next = { ...d };
    for (const [k, v] of new FormData(e.target))
      next[k] = typeof d[k] === "number" ? Number(v) : v;
    try {
      run(next);
    } catch (err) {
      display("cError", err.message + " · Showing prior study.");
    }
  };
  function line(id, label, value) {
    const row = add($(id), "div", "");
    add(row, "span", label);
    add(row, "output", value);
  }
  function show() {
    const { rows } = result.control,
      i = +$("cTime").value,
      r = rows[i],
      o = result.light.series[i];
    const span = Math.max(0.01, ...rows.map((x) => x.tip - d.base));
    view?.update(r.field, d.base, span, wire);
    display("cCold", d.base + " °C");
    display("cHot", (d.base + span).toFixed(2) + " °C");
    display("cNow", r.t.toFixed(1) + " s");
    display("cPhase", r.phase);
    Array.from($("cStages").children).forEach((el, i) =>
      el.classList.toggle("now", i === r.stage),
    );
    display("cResults", "");
    for (const [name, val] of [
      ["Tip", r.tip.toFixed(3) + " °C"],
      ["Heater", r.watts.toFixed(2) + " W"],
      ["Mirror travel", r.movement.toFixed(4) + " µm"],
      ["Phase", o.phase.toFixed(2) + " rad"],
      [
        "Visibility",
        o.visibility === null
          ? "No light"
          : (100 * o.visibility).toFixed(1) + "%",
      ],
      ["Period", result.light.spacing.toFixed(3) + " mm"],
    ])
      line("cResults", name, val);
    const channel = $("cChannel").value;
    const ys = rows.map((row, j) =>
      channel === "intensity" ? result.light.series[j].intensity : row[channel],
    );
    chart($("cTrace"), ys, i);
    display("cValue", ys[i].toFixed(4));
    chart($("cFringes"), result.light.profile(r.movement));
    display("cExtent", "±" + result.light.extent.toFixed(2) + " mm");
  }
  function flow() {
    const stages = $("cStages");
    stages.replaceChildren();
    function change(fn) {
      guard(() => {
        const program = [...d.program];
        fn(program);
        run({ ...d, program });
      });
    }
    $("cAdd").disabled = d.program.length >= 8;
    $("cAdd").onclick = () => change((a) => a.push("Cool"));
    d.program.forEach((s, i) => {
      const row = add(stages, "div", "");
      const sel = add(row, "select", "");
      sel.setAttribute("aria-label", "Stage " + (i + 1));
      for (const a of actions) add(sel, "option", a);
      sel.value = s;
      sel.onchange = () => {
        const v = sel.value;
        sel.value = s;
        change((a) => (a[i] = v));
      };
      const prev = button(row, "←", () =>
        change((a) => ([a[i], a[i - 1]] = [a[i - 1], a[i]])),
      );
      prev.disabled = i === 0;
      prev.title = "Move stage earlier";
      const drop = button(row, "×", () => change((a) => a.splice(i, 1)));
      drop.disabled = d.program.length === 1;
      drop.title = "Remove stage";
    });
    const host = $("cFlow");
    host.replaceChildren();
    const options = [
      ["Setpoint", d.target + " K", "Control"],
      ["Regulator", d.control, "Control"],
      ["Plant", d.material, "Thermal"],
      ["Detector", d.wave + " nm", "Optics"],
    ];
    for (const [label, value, key] of options) {
      if (host.children.length) add(host, "span", "→");
      const node = button(host, label, () => guard(() => edit(key)));
      add(node, "small", value);
    }
    display(
      "cLag",
      d.control === "Constant"
        ? "Open loop · Tip trip active"
        : d.sensor + " feedback · " + d.period + " s sampling",
    );
  }
  function run(next) {
    const computed = evaluate(next);
    stop();
    setDirty(false);
    result = computed;
    d = next;
    edit(active);
    const token = ++revision;
    $("cTime").max = result.control.rows.length - 1;
    $("cTime").value = $("cTime").max;
    display("cEnd", d.time + " s");
    const { shape, thermal } = result;
    display("cVolume", (shape.volume / 1000).toFixed(2) + " cm³");
    display("cFeatures", shape.features.join(" → "));
    const scale = Math.min(212 / d.length, 86 / d.flange);
    const points = shape.section
      .map(([x, y]) => [20 + x * scale, 58 - y * scale].join(","))
      .join(" ");
    $("cSketch").innerHTML =
      `<path d="M10 58H250" stroke="#557091" stroke-dasharray="5 3"/><g fill="#183f65" stroke="#55bcff"><polygon points="${points}"/><polygon transform="translate(0 116) scale(1 -1)" points="${points}"/></g><text x="18" y="118">L ${d.length} · bore Ø${d.bore} · wall ${(d.diameter - d.bore) / 2}</text>`;
    view?.shape(d, result.control.x);
    display("cLevels", "");
    for (const level of thermal.levels)
      line(
        "cLevels",
        level.x.length - 1 + " elements",
        level.tip.toFixed(5) + " °C",
      );
    display(
      "cBalance",
      "Steady full power · Δ " +
        thermal.change.toPrecision(3) +
        " K · balance " +
        thermal.levels.at(-1).residual.toExponential(1) +
        " W",
    );
    display(
      "cWarnings",
      result.warnings.join(" · ") || "Numerical preview · No screening flags",
    );
    flow();
    show();
    display("cProof", "");
    review = packet(d, build);
    review
      .then((p) => {
        if (token !== revision) return;
        for (const claim of p.claims)
          button($("cProof"), claim.id + " " + claim.component, () =>
            dialog(
              claim.component + " · Pending",
              claim.statement +
                "\n\nDepends on " +
                (claim.requires.join(", ") || "design inputs") +
                "\n\n" +
                JSON.stringify(claim.values, null, 2) +
                "\n\nRequest fingerprint\n" +
                claim.key +
                "\n\n" +
                p.authority +
                "\n\nConditional Lean source · check CI for build status\n\n" +
                lemmas,
            ),
          );
      })
      .catch(() =>
        display(
          "cProof",
          "Fingerprint unavailable · Open via localhost or an offline file.",
        ),
      );
  }
  $("cReset").onclick = () => run(initial);
  $("cSave").onclick = () => save("interferometer.json", project(d));
  $("cRequest").onclick = async () => {
    try {
      const token = revision,
        p = await review;
      if (token === revision && !dirty) save("review-request.json", p);
    } catch {
      display("cError", "Web Crypto is unavailable");
    }
  };
  $("cCsv").onclick = () => {
    const lines = [
      "time_s,state,stage,action,setpoint_K,heater_W,sensor_rise_K,tip_C,travel_um,phase_rad,central_intensity",
    ];
    result.control.rows.forEach((r, i) => {
      const o = result.light.series[i];
      lines.push(
        [
          r.t,
          r.phase,
          r.stage + 1,
          r.action,
          r.setpoint,
          r.watts,
          r.measured,
          r.tip,
          r.movement,
          o.phase,
          o.intensity,
        ].join(","),
      );
    });
    save("synthetic-scope.csv", lines.join("\n") + "\n");
  };
  $("cOpen").onclick = () => $("cFile").click();
  $("cFile").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      if (file.size > 64000) throw Error("Oversized design");
      run(parse(await file.text()));
    } catch (err) {
      display("cError", err.message);
    } finally {
      e.target.value = "";
    }
  };
  $("cFit").onclick = () => view.fit();
  $("cMesh").onclick = () => {
    wire = !wire;
    $("cMesh").setAttribute("aria-pressed", String(wire));
    show();
  };
  $("cTime").oninput = () => {
    stop();
    show();
  };
  $("cChannel").onchange = show;
  $("cEvents").onclick = () =>
    dialog(
      "State transitions",
      result.control.transitions
        .map((e) => e.t + " s    " + e.from + " → " + e.to)
        .join("\n"),
    );
  $("cPlay").onclick = () => {
    if (timer) {
      stop();
      return;
    }
    const t = $("cTime");
    if (t.value === t.max) t.value = 0;
    display("cPlay", "Pause");
    timer = setInterval(() => {
      if ($("coupled").hidden) {
        stop();
        return;
      }
      t.value = +t.value + Math.ceil(+t.max / 240);
      show();
      if (t.value === t.max) stop();
    }, 50);
  };
  run(initial);
}
