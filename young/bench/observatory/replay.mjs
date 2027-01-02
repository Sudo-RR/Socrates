export const replayFrame = `<section id="playback">
<div class="track"><label>Investigation<select id="chapter" aria-label="Investigation"></select></label>
<select id="backend" aria-label="Simulator"><option value="shot-read">Noisy detector</option><option value="analytical">Ideal detector</option></select>
<label>Journal entry<input type="range" min="0" max="0" value="0" id="step"></label>
<output class="readout" id="sequence"></output></div>
<p class="label" id="mode">Recorded offline replay · synthetic instrument · template probe, no live model</p>
<div id="frame" aria-live="polite"></div>
<details><summary>Evidence and assumptions</summary>
<p>Both simulators share one paraxial field law, so agreement between them is not sim-to-real validation. The agent sees declared capabilities, manifests it proposes and ADU arrays, never the hidden truth, which the evaluator discloses only after each run. Lean checks conditional mathematics. Only two untagged slits fall under the reviewed Rust compiler; every other admitted operation is an unverified extension awaiting proof review.</p>
<a class="source-link" href="https://github.com/Sudo-RR/Socrates/blob/main/young/theories/Models.lean" target="_blank" rel="noopener">Read the mathematical hypotheses ↗</a>
<pre class="record" id="provenance"></pre></details></section>`;

const esc = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function plot(x, values) {
  const lo = Math.min(...x), hi = Math.max(...x), top = Math.max(1, ...values);
  const px = (v) => 24 + (572 * (v - lo)) / Math.max(1, hi - lo);
  const py = (v) => 172 - (144 * v) / top;
  return `<svg viewBox="0 0 620 200" role="img" aria-label="Detector counts in ADU against pixel position; one dot per pixel read.">
  ${[28, 76, 124, 172].map((h) => `<path d="M24 ${h}H596" stroke="#304649"/>`).join("")}
  ${values.map((v, i) => `<circle cx="${px(x[i])}" cy="${py(v)}" r="4" fill="white" stroke="#142427"/>`).join("")}
  </svg><div class="readout">${(lo / 1000).toFixed(1)} to ${(hi / 1000).toFixed(1)} mm · up to ${top.toFixed(0)} ADU</div>`;
}

function diagram(graph) {
  function path(port, start, end, y) {
    const items = graph.filter((e) => e.port === port);
    return items
      .map((e, i) => {
        const x = start + ((end - start) * (i + 1)) / (items.length + 1);
        return `<g transform="translate(${x},${y})"><circle r="16" fill="#142427" stroke="#bce8cb"/>
      <path d="M-12 0H12" transform="rotate(${-e.degrees})" stroke="#e7c387" stroke-width="3"/>
      <text y="34">${esc(e.kind)} ${e.degrees}°</text></g>`;
      })
      .join("");
  }
  return `<svg viewBox="0 0 640 215" role="img" aria-label="Two marked optical paths combine before the output analyser. Component axes are shown in amber.">
  <g stroke="#789292" stroke-width="2" fill="none">
  <path d="M28 100 82 45H318L378 100H608M28 100 82 155H318L378 100"/>
  <circle cx="28" cy="100" r="8" fill="#e7c387"/><path d="M608 76V124" stroke-width="6"/></g>
  <g fill="#f1f1e8" font-family="PlexMono,monospace" text-anchor="middle" font-size="12">
  <text x="78" y="30">L</text><text x="78" y="188">R</text><text x="490" y="52">OUTPUT</text>
  ${path("L", 82, 318, 45)}${path("R", 82, 318, 155)}${path("out", 378, 608, 100)}</g></svg>`;
}

export function investigations(trace) {
  const runs = {};
  for (const e of trace.events) {
    const [scenario, backend] = e.id.split("/");
    ((runs[scenario] ??= {})[backend] ??= []).push(e);
  }
  return runs;
}

export function describe(e, byId) {
  const d = e.data;
  switch (e.kind) {
    case "Theory":
      return { title: "Hypothesis entered", html: `<p class="equation">${esc(d.equation)}</p><p>${e.parents.length ? "Derived from " + e.parents.map((p) => esc(byId[p]?.data.equation ?? p)).join(", ") : "Public or randomly generated seed"}.</p>` };
    case "Proposal": {
      const c = d.change, s = c.specification;
      return { title: c.revision ? "Revised proposal" : c.source ? "Handed-in proposal" : "Proposed experiment",
        html: `<p>${s.slits} slit${s.slits > 1 ? "s" : ""} · ${(+s.wavelength_nm).toFixed(0)} nm · ${(+s.distance_mm).toFixed(0)} mm rail · ${esc(s.mode)} pixels${s.tag != null ? " · marks 0°/" + s.tag + "°" : ""}${s.analyser != null ? " · analyser " + s.analyser + "°" : ""}</p>
        <p>${c.manifest.specification.positions_um.length} pixels · ${c.bits != null ? (+c.bits).toFixed(3) + " bits expected" : c.answering ? "answering " + esc(c.answering.join(", ")) : esc(c.source ?? "")}</p>` };
    }
    case "Critique":
      return { title: d.blocking ? "Objection · blocks execution" : "Objection · must be resolved", html: `<p>${esc(d.objection)}</p>` };
    case "Decision":
      return { title: "Decision · " + d.status, html: `<p class="readout">${esc(d.status)}${d.reasons.length ? " · " + esc(d.reasons.join(", ")) : ""}</p>` };
    case "Observation": {
      const guard = byId[e.parents[0]], prop = guard && byId[guard.parents[0]];
      const x = prop?.data.change.manifest.specification.positions_um ?? d.values.map((_, i) => i);
      return { title: "Observation · " + d.source, html: plot(x, d.values) };
    }
    case "Posterior":
      return { title: "Posterior over hypotheses", html: `<div class="rows">${Object.entries(d.probabilities).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => `<p><b>${(100 * v).toFixed(1)}%</b> · ${esc(k)}</p>`).join("")}</div>` };
    case "Assessment":
      return { title: "Stopping rule", html: `<p class="readout">${esc(d.conclusion)}</p>` };
    case "Analysis":
      return analysis(d.method, d.results);
    default:
      return { title: e.kind, html: "" };
  }
}

function analysis(method, r) {
  if (method === "design search") {
    const counts = {};
    r.candidates.forEach((c) => (counts[c.status] = (counts[c.status] ?? 0) + 1));
    return { title: "Design search · " + r.strategy + " · " + r.objective, scrub: r.candidates,
      html: `<p>Rivals: ${esc(r.rivals.join(" · "))}${r.target ? " · target " + esc(r.target.join(" ")) : ""}</p><p>${Object.entries(counts).map(([k, v]) => v + " " + k).join(" · ")}</p>` };
  }
  if (method === "generated probe")
    return { title: "Generated probe · " + (r.mode === "live" ? "live model" : "template, no model") + " · " + r.status,
      html: `<p>${esc(JSON.stringify(r.result?.observables ?? {}))}</p><p>Proposals: ${esc((r.result?.proposals ?? []).map((p) => `${p.function}(${p.multiple}·${p.length}·k) as ${p.role}`).join(", ") || "none")}</p><pre class="record">${esc(r.source ?? "")}</pre>` };
  if (method === "mutation and Elo tournament")
    return { title: "Evolution and Elo tournament",
      html: `<p>${r.added.length} added · ${r.dropped.length} dropped · ${r.edits.filter((x) => x.rejected).length} edits rejected</p>${Object.entries(r.elo).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([k, v]) => `<p>${v.toFixed(0)} · ${esc(k)}</p>`).join("")}` };
  if (method === "over-complete optical graph pruning")
    return { title: "Graph pruning · " + (r.feasible ? "feasible" : "no feasible design"), scrub: r.trace,
      html: diagram(r.final) + `<pre class="record">${esc(r.diagram)}</pre><p>Classical polarisation with postselection. This does not establish quantum erasure.</p>` };
  if (method === "investigation summary")
    return { title: "Outcome · " + r.outcome,
      html: `<p>${esc(r.reason)}</p><p>Leader ${esc(r.leader)}${r.interval ? " · V in [" + r.interval.map((v) => v.toFixed(3)).join(", ") + "]" : ""}</p><p>${r.batches} batches · ${r.observations} pixels · ${r.rejected_candidates} candidates rejected · ${r.objections} objections${r.unresolved.length ? " · unresolved: " + esc(r.unresolved.map((u) => u.assumption).join(", ")) : ""}</p>` };
  if (method === "evaluator disclosure after the run")
    return { title: "Evaluator disclosure · revealed after the run",
      html: `<p>Hidden truth: ${esc(JSON.stringify(r.truth.physics))}</p><p>Faults: ${esc(JSON.stringify(r.truth.faults))}</p><p class="readout">Scored ${esc(r.category)}</p>` };
  return { title: method, html: `<pre class="record">${esc(JSON.stringify(r).slice(0, 600))}</pre>` };
}

export function wireReplay(trace) {
  const el = (id) => document.getElementById(id);
  const byId = Object.fromEntries(trace.events.map((e) => [e.id, e]));
  const runs = investigations(trace);
  el("chapter").innerHTML = Object.keys(runs).map((k) => `<option>${esc(k)}</option>`).join("");
  const show = () => {
    const run = runs[el("chapter").value]?.[el("backend").value] ?? [];
    el("step").max = Math.max(0, run.length - 1);
    const step = Math.min(+el("step").value, run.length - 1);
    const e = run[step];
    el("sequence").textContent = `${step + 1} / ${run.length}`;
    if (!e) return;
    const view = describe(e, byId);
    el("frame").innerHTML = `<h2>${esc(view.title)}</h2><div id="reading">${view.html}</div><div id="controls"></div>`;
    const record = (value) =>
      (el("provenance").textContent = JSON.stringify({ head: trace.head, commit: trace.header.commit, id: e.id, parents: e.parents, sha256: e.sha256, ...value }, null, 2));
    record({ data: e.data });
    if (view.scrub?.length) {
      el("controls").innerHTML = `<label>Item<input id="item" type="range" min="0" max="${view.scrub.length - 1}" value="0"></label><p class="readout" id="itemtext"></p>`;
      const update = () => {
        const row = view.scrub[+el("item").value];
        el("itemtext").textContent = row.specification
          ? `${+el("item").value + 1} / ${view.scrub.length} · ${row.status}${row.reason ? " · " + row.reason : ""}${row.bits != null ? " · " + (+row.bits).toFixed(3) + " bits" : ""}`
          : `${row.step}${row.removed ? " · removed " + row.removed.kind + " " + row.removed.degrees + "° on " + row.removed.port : ""} · ${row.accepted === false ? "rejected" : "kept"}`;
        record({ item: row });
      };
      el("item").oninput = update;
      update();
    }
  };
  el("backend").onchange = show;
  el("chapter").onchange = () => {
    el("step").value = 0;
    show();
  };
  el("step").oninput = show;
  show();
}
