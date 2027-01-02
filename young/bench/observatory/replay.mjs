export const replayFrame = `<section id="playback">
<div class="track"><select id="backend" aria-label="Simulator"><option value="shot-read">Noisy detector</option><option value="analytical">Ideal detector</option></select>
<label>Investigation step<input type="range" min="0" max="6" value="0" id="step"></label>
<output class="readout" id="sequence"></output></div>
<p class="label">Archived simulation · seed 42 · independent of bench edits</p>
<label>Jump to a result
<select id="chapter">
<option>Search utility and rejected designs</option>
<option>Particles vs waves · posterior</option>
<option>Finite slits · envelope test</option>
<option>Sampling guard · revision</option>
<option>Coherence · Fourier probe and Elo</option>
<option>Detector fault · calibration</option>
<option>Polarisation · graph pruning</option>
</select></label>
<div id="frame" aria-live="polite"></div>
<details><summary>Evidence and assumptions</summary>
<p>These runs share a paraxial field law. Independent calibration and measured counts are required to test it. Lean checks conditional mathematics. The virtual guards here extend beyond the verified hardware policy.</p>
<a class="source-link" href="https://github.com/Sudo-RR/Socrates/blob/main/young/theories/Models.lean" target="_blank" rel="noopener">Read the mathematical hypotheses ↗</a>
<pre class="record" id="provenance"></pre></details></section>`;

function plot(lines, ids, values) {
  const high = Math.max(1, ...lines.flat(), ...values);
  const x = (i) => 24 + (572 * i) / (lines[0].length - 1);
  const y = (v) => 172 - (144 * v) / high;
  return `<svg viewBox="0 0 620 200" role="img" aria-label="Signal in ADU against detector position. White dots show samples.">
  ${[28, 76, 124, 172].map((h) => `<path d="M24 ${h}H596" stroke="#304649"/>`).join("")}
  ${lines.map((row, j) => `<polyline points="${row.map((v, i) => x(i) + "," + y(v)).join(" ")}" fill="none" stroke="${j ? "#bce8cb" : "#e7c387"}" stroke-width="2" stroke-dasharray="${j || lines.length === 1 ? "none" : "6 4"}"/>`).join("")}
  ${ids.map((i, j) => `<circle cx="${x(i)}" cy="${y(values[j])}" r="4" fill="white" stroke="#142427"/>`).join("")}
  </svg>`;
}

export function wireReplay(trace) {
  const el = (id) => document.getElementById(id);
  const events = Object.fromEntries(
    trace.events.map((e) => [e.id, e.data.results]),
  );
  const titles = [
    "Which design earns a measurement?",
    "Can independent trajectories explain the dark fringes?",
    "What happens beyond the central fringes?",
    "Would this detector resolve the fringes?",
    "Did the light lose coherence?",
    "Can the detector mimic a change in physics?",
    "Which components restore contrast?",
  ];
  const show = () => {
    const step = Number(el("step").value),
      run = events[el("backend").value];
    el("sequence").textContent = `${step + 1} / 7`;
    el("chapter").selectedIndex = step;
    const view = el("frame");
    view.innerHTML = `<h2>${titles[step]}</h2><div id="controls"></div><div id="reading"></div>`;
    const reading = el("reading");
    function record(value) {
      el("provenance").textContent = JSON.stringify(
        { head: trace.head, commit: trace.header.commit, ...value },
        null,
        2,
      );
    }
    function scrub(label, rows, start, render) {
      el("controls").innerHTML =
        `<label>${label}<input id="item" type="range" min="0" max="${rows.length - 1}" value="${start}"></label>`;
      const update = () => render(rows[+el("item").value], +el("item").value);
      el("item").oninput = update;
      update();
    }
    if (step === 0) {
      const rows = run.landscape.evaluations;
      scrub(
        "Search proposal",
        rows,
        rows.findIndex((r) => r.utility === run.landscape.best.utility),
        (r, i) => {
          const a = r.specification;
          reading.innerHTML = `<p class="readout">${i + 1} / ${rows.length} · ${r.status}</p>
       <p>${a.slits} slits · ${a.wavelength_nm.toFixed(1)} nm · ${a.distance_mm.toFixed(0)} mm · ${a.mode} detector</p>
       <p>${r.reason || (r.utility ? r.utility.toFixed(4) + " bits per cost unit" : "No utility assigned for this comparison.")}</p>`;
          record(r);
        },
      );
    } else if (step <= 2) {
      const c = run.comparisons[step - 1],
        p = c.plan;
      const width = p.positions_um.at(-1) / 1000;
      reading.innerHTML = `<p>${c.initial.objections[0]?.rationale || "The rival predicts a uniform plateau inside this window."} Eight positions were selected before readout.</p>
       ${plot(p.means_adu, p.selected, c.observed_adu)}
       <div class="readout">±${width.toFixed(2)} mm · ADU · dashed ${p.labels[0]} · solid ${p.labels[1]}</div>
       <p>${c.fit.outcome} · ${p.labels.map((s, i) => s + " " + (100 * c.fit.posterior[i]).toFixed(2) + "%").join(" / ")}</p>`;
      record(c);
    } else if (step === 3) {
      scrub("Original → revised", run.guard, 0, (r) => {
        reading.innerHTML = `<p class="readout">${r.reason || r.status} · ${r.execution}</p><p>${r.specification.mode} detector · ${r.specification.separation_um} µm spacing · ${r.specification.distance_mm} mm rail</p>`;
        record(r);
      });
    } else if (step <= 5) {
      const c = step === 4 ? run.partial : run.detector,
        d = c.diagnosis;
      reading.innerHTML = `<p>${c.objection.objections[0].rationale}. The simulation supplies separate shutter and pixel-width checks.</p>
       ${plot([c.observed_adu], [], [])}
       <div class="readout">±16 mm · ADU · ${d.calibration.pitch_um} µm pixel · ${d.calibration.dark_e_s.toFixed(1)} dark electrons/s</div>
       <p>${d.outcome} · best grid visibility ${d.estimate.toFixed(2)}</p>`;
      if (step === 4) {
        reading.innerHTML += `<p>Fourier probe · ${run.probe.proposal?.cycles_per_window ?? "unresolved"} cycles per scan</p><div id="fitness"></div>`;
        scrub("Mutation round", run.evolution, 0, (r, i) => {
          const top = r.elo.indexOf(Math.max(...r.elo));
          el("fitness").textContent =
            `Round ${i + 1} · ${r.formulas.length} candidates · Elo leader ${r.formulas[top]} · evidence ${r.evidence.outcome}`;
          record({ diagnosis: d, probe: run.probe, round: r });
        });
      } else record(c);
    } else {
      const g = events.polarisation;
      scrub(
        "Component removals",
        [
          { remaining: g.catalogue.map((_, i) => i), ...g.initial },
          ...g.deletions,
        ],
        0,
        (r, i) => {
          const path = (port) =>
            r.remaining
              .map((k) => g.catalogue[k])
              .filter((e) => e.port === port)
              .map((e) => e.kind + " " + e.degrees + "°")
              .join(" → ") || "clear";
          reading.innerHTML = `<p class="readout">${i} removed · ${r.remaining.length} remaining</p>
       ${diagram(g, r.remaining)}
       ${["L", "R", "out"].map((p) => `<p>${p} · ${path(p)}</p>`).join("")}
       <p>Contrast ${r.marked.contrast.toFixed(2)} → ${r.selected.contrast.toFixed(2)} · throughput ${(100 * r.selected.throughput).toFixed(1)}%</p>
       <p>Classical polarisation and postselection. This experiment alone cannot establish quantum erasure.</p>`;
          record(r);
        },
      );
    }
  };
  el("backend").onchange = show;
  el("chapter").onchange = () => {
    el("step").value = el("chapter").selectedIndex;
    show();
  };
  el("step").oninput = show;
  show();
}

function diagram(graph, ids) {
  function path(port, start, end, y) {
    const items = ids
      .map((i) => graph.catalogue[i])
      .filter((e) => e.port === port);
    return items
      .map((e, i) => {
        const x = start + ((end - start) * (i + 1)) / (items.length + 1);
        return `<g transform="translate(${x},${y})"><circle r="16" fill="#142427" stroke="#bce8cb"/>
      <path d="M-12 0H12" transform="rotate(${-e.degrees})" stroke="#e7c387" stroke-width="3"/>
      <text y="34">${e.degrees}°</text></g>`;
      })
      .join("");
  }
  return `<svg viewBox="0 0 640 215" role="img" aria-label="Two marked optical paths combine before the output analyser. Component axes are shown in amber.">
  <g stroke="#789292" stroke-width="2" fill="none">
  <path d="M28 100 82 45H318L378 100H608M28 100 82 155H318L378 100"/>
  <circle cx="28" cy="100" r="8" fill="#e7c387"/><path d="M608 76V124" stroke-width="6"/></g>
  <g fill="#f1f1e8" font-family="PlexMono,monospace" text-anchor="middle" font-size="14">
  <text x="78" y="30">L</text><text x="78" y="188">R</text><text x="490" y="52">OUTPUT</text>
  ${path("L", 82, 318, 45)}${path("R", 82, 318, 155)}${path("out", 378, 608, 100)}</g></svg>`;
}
