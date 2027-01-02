import { rank, rms } from "./search.mjs";
const el = (id) => document.getElementById(id);
const write = (id, text) => (el(id).textContent = text);

// Retain native button focus when the selected case changes.
export function overview(
  data,
  cases,
  current,
  rival,
  select,
  review,
  sameSetup,
) {
  const ref = cases[0],
    s = current.setup;
  const names = [
    "Coherent reference",
    "No cross term",
    "Partial coherence",
    "Altered phase",
  ];
  names.forEach((name, i) => {
    let row = el("model-" + i);
    if (!row) {
      row = document.createElement("button");
      row.id = "model-" + i;
      row.onclick = () => select(i);
      el("curves").append(row);
    }
    const c = cases[i];
    row.setAttribute("aria-pressed", current.id === i);
    const points = c.prediction
      ?.map((v, k) => k + "," + (100 - 98 * v))
      .join(" ");
    row.innerHTML =
      "<span>" +
      name +
      "<small>" +
      (i === 3 ? "1.25 × phase" : "V = " + c.profile.visibility_pct + "%") +
      "</small></span>" +
      (points
        ? '<svg aria-hidden="true" viewBox="0 0 600 104" preserveAspectRatio="none"><polyline points="' +
          points +
          '" fill="none" stroke="currentColor" vector-effect="non-scaling-stroke" stroke-width="1.5"/></svg>'
        : "Withheld");
  });
  const rows = rank(data.grid, rival);
  const best = rows[0];
  const bars = rows.map(({ score, a }) => {
    const bar = document.createElement("i");
    bar.style.height =
      score === null
        ? "100%"
        : Math.max(5, (100 * score) / (best.score || 1)) + "%";
    bar.className = score === null ? "denied" : "";
    bar.title =
      a.setup.rail_mm +
      " mm / " +
      a.setup.centres_um +
      " μm · " +
      (score === null ? "blocked" : score.toFixed(4));
    return bar;
  });
  el("scores").replaceChildren(...bars);
  write(
    "ranking",
    names[rival] +
      " vs reference · " +
      rows.length +
      " designs · " +
      rows.filter((r) => r.score === null).length +
      " blocked" +
      (best.score === null ? "" : " · best RMS " + best.score.toFixed(3)),
  );
  const admitted = !!current.prediction;
  const paired = admitted && current.id !== 0 && sameSetup(current, ref);
  write(
    "question",
    !admitted
      ? "Can this setup run?"
      : current.id === 1
        ? "Would fringes rule it out?"
        : current.id === 3
          ? "Does the spacing shift?"
          : "Do the minima agree?",
  );
  write(
    "difference",
    !admitted
      ? current.decision.reasons.join(", ")
      : paired
        ? "RMS gap " +
          rms(ref.prediction, current.prediction).toFixed(4) +
          " across " +
          current.prediction.length +
          " pixels. Test against calibrated uncertainty."
        : current.id === 0
          ? "Resolved counts above the predicted minima could challenge the model after calibration."
          : "Changed setup. Freeze a matching control before comparing counts.",
  );
  write(
    "objection",
    !admitted
      ? "Withhold judgment"
      : current.id === 2
        ? "Could pixels blur the bands?"
        : current.id === 1
          ? "Could waves lose coherence?"
          : review[0],
  );
  write(
    "check",
    !admitted
      ? "Resolve the admission checks before drawing a physical conclusion."
      : current.id === 2
        ? "Repeat with finer pixels at fixed geometry. Pixel averaging also lowers contrast."
        : review[3],
  );
  write(
    "period",
    "Reference λL/d = " +
      ((s.wave_nm * s.rail_mm) / s.centres_um / 1000).toFixed(3) +
      " mm",
  );
  write(
    "spec",
    s.wave_nm + " nm  /  " + s.rail_mm + " mm  /  " + s.pitch_um + " μm pitch",
  );
  write(
    "decision",
    current.decision.status +
      " · " +
      (admitted ? "synthetic prediction" : current.decision.reasons.join(", ")),
  );
  const events = data.discovery.events;
  const searches = events.filter(
    (e) => e.kind === "Analysis" && e.data.method === "design search",
  );
  const candidates = searches.reduce((n, e) => n + e.data.results.candidates.length, 0);
  const runs = new Set(events.map((e) => e.id.split("/").slice(0, 2).join("/"))).size;
  write("proposal", runs + " investigations · " + candidates + " designs judged by the guard");
  const outcomes = events.filter(
    (e) => e.kind === "Analysis" && e.data.method === "evaluator disclosure after the run",
  );
  write(
    "utility",
    outcomes.filter((e) => e.data.results.category === "correct").length +
      " / " + outcomes.length + " replayed runs scored correct",
  );
}
