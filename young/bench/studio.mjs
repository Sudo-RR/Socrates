import { capture, replay } from "./record.mjs";
import { canonical } from "./study.mjs";
import {
  draft,
  history,
  editStudy,
  parseStudy,
  preview,
  request,
  survey,
  contracts,
} from "./study.mjs";
import { equipment } from "./campaign.mjs";
import objective from "./objective.json";
import setup from "./reference-setup.json";
import { youngProject } from "../../platform/project.mjs";
const $ = (id) => document.getElementById(id);
const add = (parent, tag, value) => {
  const el = document.createElement(tag);
  el.textContent = value;
  parent.append(el);
  return el;
};
function button(parent, label, action, pressed) {
  const b = add(parent, "button", label);
  if (pressed !== undefined) b.setAttribute("aria-pressed", String(pressed));
  b.onclick = action;
  return b;
}
function download(name, data) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  a.download = name + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function plot(module, s, w) {
  const r = new WebAssembly.Instance(module).exports;
  const curves = [0, 1].map((mode) => {
    r.configure(
      w,
      s.distance_mm,
      s.separation_um,
      s.slit_um,
      s.pitch_um,
      20,
      42,
      mode,
    );
    return Array.from({ length: r.metric(3) }, (_, i) => r.probability(i));
  });
  const ctx = $("pairPlot").getContext("2d"),
    peak = Math.max(...curves.flat());
  ctx.clearRect(0, 0, 1120, 200);
  curves.forEach((ys, j) => {
    ctx.beginPath();
    ctx.lineWidth = 2.6;
    ctx.strokeStyle = j ? "#ffd395" : "#66cdff";
    ctx.setLineDash(j ? [9, 5] : []);
    ys.forEach((y, i) =>
      ctx.lineTo(((i + 0.5) * 1120) / ys.length, 194 - (y * 182) / peak),
    );
    ctx.stroke();
  });
}
export function studio(module, simulate) {
  const state = history(draft(objective, setup)),
    equipmentList = equipment();
  const controls = {
    railL: "distance_mm",
    maskD: "separation_um",
    pixelP: "pitch_um",
  };
  let selected = 2,
    rows,
    cacheKey,
    dirty = false;
  function message(s) {
    $("studyNotice").textContent = s;
  }
  function safe(fn) {
    try {
      message("");
      fn();
    } catch (e) {
      message(e.message);
    }
  }
  function change(fn) {
    safe(() => {
      state.commit(editStudy(state.value, fn));
      render();
    });
  }
  function select(i) {
    selected = i;
    path(state.value);
  }
  function move(l) {
    change((d) => (d.setup.distance_mm = l));
  }
  function path({ project: p, setup: s }) {
    const entities = p.entities,
      view = $("railView"),
      x = 220 + (335 * s.distance_mm) / 3000;
    const on = (i) =>
      p.links.some((l) => l.from === youngProject.links[i].from);
    const coords = [70, 185, x];
    view.innerHTML = `<defs><linearGradient id="lightCone"><stop stop-color="#1c96ff" stop-opacity=".64"/><stop offset="1" stop-color="#438dff" stop-opacity=".1"/></linearGradient></defs>
 <path d="M20 94H595M20 102H595" stroke="#456487" stroke-dasharray="4 4"/>
 ${on(0) ? '<path d="M70 98H185" stroke="#4fbbff" stroke-width="3"/>' : ""}
 ${on(0) && on(1) ? `<path d="M185 98 L${x} 53V143Z" fill="url(#lightCone)" stroke="#448cde"/>` : ""}
 <path d="M185 159v15m0-7H${x}m0-8v15" stroke="#72c5ff"/>
 <text x="${(185 + x) / 2}" y="191" text-anchor="middle">${s.distance_mm} mm</text>
 ${entities
   .map(
     (e, i) => `<g data-part="${e.id}" transform="translate(${coords[i]} 98)">
 <text text-anchor="middle" y="-71">0${i + 1}  ${e.label}</text>
 <rect x="-41" y="-58" width="82" height="116" rx="5" fill="transparent" stroke="${i === selected ? "#4bbaff" : "none"}" stroke-dasharray="5 4"/>
 ${['<rect x="-31" y="-16" width="56" height="32" fill="#203d59" stroke="#8ba8c7"/><path d="M-24 -11v22m8-22v22m8-22v22M0 -11v22" stroke="#89aaca"/><rect x="25" y="-9" width="8" height="18" fill="#6ed1ff"/>', '<path d="M0 -44v35M0 -4v8M0 9v35" stroke="#abc6df" stroke-width="9"/>', '<rect x="-5" y="-48" width="16" height="96" fill="#2a4a6c" stroke="#93b8d8"/><path d="M-6 -43v86" stroke="#59c8ff" stroke-width="4"/>'][i]}</g>`,
   )
   .join("")}`;
    const parts = $("parts"),
      wires = $("wires");
    parts.replaceChildren();
    wires.replaceChildren();
    entities.forEach((e, i) => {
      const b = button(parts, e.label, () => select(i), selected === i);
      add(b, "small", e.position[0].toFixed(3) + " m");
      button(wires, e.label, () => select(i), i === selected);
      if (i < 2) {
        const link = youngProject.links[i];
        const btn = button(
          wires,
          on(i) ? "nm →" : "＋",
          () =>
            change((d) => {
              d.project.links = on(i)
                ? d.project.links.filter((l) => l.from !== link.from)
                : [...d.project.links, { ...link }].sort((a, b) =>
                    b.from.localeCompare(a.from),
                  );
            }),
          on(i),
        );
        btn.className = "wire";
        btn.id = "wire" + i;
        btn.title =
          (on(i) ? "Disconnect " : "Connect ") +
          e.label +
          " → " +
          entities[i + 1].label;
        btn.setAttribute("aria-label", btn.title);
      }
    });
    $("portInfo").textContent = [
      "Source · Wavelength output in nm",
      "Aperture · " +
        s.slit_um +
        " µm width, " +
        s.separation_um +
        " µm centre spacing",
      "Detector · " +
        s.pitch_um +
        " µm pitch. Drag the sensor to snap along the rail.",
    ][selected];
  }
  const view = $("railView");
  let drag;
  view.onpointerdown = (e) => {
    const part = e.target.closest("[data-part]")?.dataset.part;
    if (!part) return;
    select(["laser", "slits", "ccd"].indexOf(part));
    if (part === "ccd") {
      drag = { id: e.pointerId, start: e.clientX };
      view.setPointerCapture(e.pointerId);
    }
  };
  view.onpointercancel = () => (drag = null);
  view.onpointerup = (e) => {
    if (!drag || drag.id !== e.pointerId) return;
    const moved = Math.abs(e.clientX - drag.start) > 4;
    drag = null;
    if (!moved) return;
    const x = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      view.getScreenCTM().inverse(),
    ).x;
    const target = ((x - 220) * 3000) / 335;
    move(
      [...equipmentList.distance_mm].sort(
        (a, b) => Math.abs(a - target) - Math.abs(b - target),
      )[0],
    );
  };
  const build = $("studio").dataset.build;
  $("buildLabel").textContent = "Build " + build.slice(0, 12);
  let record;
  function evidence() {
    if (!record) return;
    const same =
      !dirty && canonical(record.review.study) === canonical(state.value);
    $("boundStudy").textContent =
      (same ? "Matches current design" : "Earlier design · settings changed") +
      " · " +
      record.outcome +
      " · " +
      record.trace.job.spent.toLocaleString() +
      " synthetic hits";
    $("recordSave").disabled = false;
  }
  $("recordSave").onclick = () => download("young-record", record);
  $("recordOpen").onclick = () => $("recordFile").click();
  $("recordFile").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const label = $("replayState");
    try {
      if (file.size > 2000000) throw Error("File exceeds 2 MB");
      const result = replay(module, JSON.parse(await file.text()), build);
      label.textContent =
        "File reproduced · " +
        result.outcome +
        " · " +
        result.trace.job.spent +
        " simulated hits. No proof status changed.";
    } catch (err) {
      label.textContent = "Replay failed · " + err.message;
    } finally {
      e.target.value = "";
    }
  };
  function render() {
    evidence();
    const d = state.value,
      { setup: s, objective: o } = d;
    $("backEdit").disabled = !state.canUndo;
    $("forwardEdit").disabled = !state.canRedo;
    if (!dirty) {
      $("sweepWaves").value = o.wavelengths_nm.join(", ");
      $("sweepBudget").value = o.budget_detected;
      $("sweepPeak").value = o.minimum_peak_counts;
    }
    for (const [id, k] of Object.entries(controls)) $(id).value = s[k];
    path(d);
    const key = JSON.stringify(o);
    if (cacheKey !== key) {
      rows = survey(module, d);
      cacheKey = key;
    }
    const matrix = $("matrix");
    matrix.replaceChildren();
    const count = rows.filter((r) => r.compatible).length;
    $("choices").textContent = count + " / " + rows.length + " compatible";
    $("chooseFirst").disabled = !count;
    const cell = (t) => add(matrix, "span", t);
    cell("d / p · µm");
    for (const l of equipmentList.distance_mm) cell(l + " mm");
    let current;
    for (const sep of equipmentList.separation_um)
      for (const pitch of equipmentList.pitch_um) {
        cell(sep + " / " + pitch);
        for (const l of equipmentList.distance_mm) {
          const match = (v) =>
            v.distance_mm === l &&
            v.separation_um === sep &&
            v.pitch_um === pitch;
          const row = rows.find((r) => match(r.setup));
          if (match(s)) current = row;
          const b = button(
            matrix,
            Math.min(...row.points.map((x) => x.pixels)).toFixed(2),
            () => change((v) => (v.setup = row.setup)),
            match(s),
          );
          b.dataset.pass = row.compatible;
          b.title =
            l +
            " mm · " +
            sep +
            " µm · " +
            pitch +
            " µm · " +
            (row.compatible ? "candidate" : "fails preview");
          b.setAttribute(
            "aria-label",
            b.title + " · " + b.textContent + " pixels per fringe",
          );
        }
      }
    const table = $("waveRows");
    table.replaceChildren();
    for (const pt of current.points) {
      const tr = add(table, "tr", "");
      for (const n of [
        pt.w,
        pt.spacing.toFixed(3),
        pt.pixels.toFixed(2),
        pt.periods.toFixed(2),
      ])
        add(tr, "td", n);
    }
    const faulty = current.points.find(
      (pt) => pt.blocked || pt.pixels < 8 || pt.periods < 8 || pt.periods >= 55,
    );
    $("limiting").dataset.fail = !!faulty;
    $("limiting").textContent = faulty
      ? faulty.w +
        " nm · " +
        (faulty.pixels < 8
          ? "Insufficient samples per fringe"
          : faulty.periods < 8
            ? "Too few periods on sensor"
            : "Outside estimator range")
      : "All wavelengths meet the campaign geometry thresholds.";
    let plan,
      verdict = $("verdictDraft");
    try {
      plan = preview(module, d);
      verdict.textContent = "Compatible with simulator";
    } catch (e) {
      verdict.textContent = e.message;
    }
    verdict.dataset.fail = !plan;
    $("schedule").replaceChildren();
    $("allocation").textContent = plan
      ? plan.cap.toLocaleString() +
        " hits maximum per wavelength · " +
        plan.steps.length +
        " steps"
      : "Resolve the design before simulation.";
    if (plan)
      plan.steps.forEach((step, i) => {
        const line = add(
          $("schedule"),
          "div",
          String(i + 1).padStart(2, "0") +
            "  " +
            step.id.split("-")[0] +
            (step.i === null ? "" : " · " + o.wavelengths_nm[step.i] + " nm"),
        );
        line.title = step.uses.join(", ");
      });
    for (const id of ["sendSweep", "reviewFile", "saveStudy"])
      $(id).disabled = dirty || (!plan && id !== "saveStudy");
    const picker = $("whichWave"),
      old = +picker.value;
    picker.replaceChildren();
    for (const w of o.wavelengths_nm)
      add(picker, "option", w + " nm").value = w;
    if (o.wavelengths_nm.includes(old)) picker.value = old;
    picker.onchange = () => plot(module, s, +picker.value);
    $("pairPlot").hidden = picker.disabled = d.project.links.length !== 2;
    if (!picker.disabled) picker.onchange();
  }
  for (const [id, key] of Object.entries(controls)) {
    for (const n of equipmentList[key]) add($(id), "option", n);
    $(id).onchange = () => change((d) => (d.setup[key] = +$(id).value));
  }
  for (const [, label, scope, ids] of contracts) {
    const b = button($("claimList"), label, () => {
      $("docTitle").textContent = label + " · Pending";
      $("content").textContent =
        scope +
        "\n\n" +
        ids +
        "\n\nThese are requested properties. No checked Rust implementation or refinement evidence is attached.\n\n" +
        {
          V: "young/HANDOFF.md",
          E: "young/EXECUTION.md",
          O: "young/ORCHESTRATION.md",
        }[ids[0]] +
        (ids.includes(" E") ? " + young/EXECUTION.md" : "");
      $("replay").hidden = true;
      $("reader").showModal();
    });
    add(b, "small", "Pending ›");
  }
  $("purpose").oninput = () => {
    dirty = true;
    evidence();
    message("Apply the objective to refresh the preview.");
    for (const id of ["sendSweep", "reviewFile", "saveStudy"])
      $(id).disabled = true;
  };
  $("purpose").onsubmit = (e) => {
    e.preventDefault();
    safe(() => {
      state.commit(
        editStudy(state.value, (d) =>
          Object.assign(d.objective, {
            wavelengths_nm: $("sweepWaves").value.split(",").map(Number),
            budget_detected: +$("sweepBudget").value,
            minimum_peak_counts: +$("sweepPeak").value,
          }),
        ),
      );
      dirty = false;
      render();
    });
  };
  $("applyAgent").onclick = () =>
    change((d) => {
      d.setup = JSON.parse($("agentSetup").value);
    });
  $("chooseFirst").onclick = () =>
    change((d) => (d.setup = rows.find((r) => r.compatible).setup));
  $("backEdit").onclick = () => {
    state.undo();
    dirty = false;
    message("");
    render();
  };
  $("forwardEdit").onclick = () => {
    state.redo();
    dirty = false;
    message("");
    render();
  };
  $("saveStudy").onclick = () => download("young-study", state.value);
  $("reviewFile").onclick = () =>
    safe(() => download("young-review", request(module, state.value)));
  $("loadStudy").onclick = () => $("studyFile").click();
  $("studyFile").onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      if (f.size > 64000) throw Error("Study exceeds 64 kB");
      state.commit(parseStudy(await f.text()));
      dirty = false;
      render();
      message("Study loaded. No execution or proof state imported.");
    } catch (err) {
      message(err.message);
    } finally {
      e.target.value = "";
    }
  };
  $("dockSide").onclick = () => $("docks").classList.toggle("flipped");
  $("dockSize").oninput = () =>
    $("studio").style.setProperty("--inspector", $("dockSize").value + "px");
  $("sendSweep").onclick = () =>
    safe(() => {
      const d = state.value;
      preview(module, d);
      simulate(d, (trace) =>
        safe(() => {
          record = capture(module, d, trace, build);
          evidence();
        }),
      );
    });
  render();

  return (l) => {
    if (dirty)
      throw Error(
        "Apply the pending Studio objective before importing the rail",
      );
    const next = editStudy(state.value, (d) => {
      d.setup.distance_mm = l;
      d.project.links = structuredClone(youngProject.links);
    });
    state.commit(next);
    render();
    message(
      "Imported optical path and " +
        l +
        " mm distance. Other Studio settings retained.",
    );
  };
}
