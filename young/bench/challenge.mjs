import { campaign, compile, equipment } from "./campaign.mjs";
function run(module, spec, site, proposal) {
  const c = campaign(module, spec, proposal, { site });
  while (["queued", "running"].includes(c.job.status)) c.lab.advance();
  return c.trace();
}
export function score(t) {
  const j = t.job;
  return {
    complete: j.status === "complete",
    spent: j.spent,
    capStops: j.results.filter((r) => r.reason === "cap").length,
    meanAbsoluteError_mm: j.results.length
      ? j.results.reduce(
          (a, r) => a + Math.abs(r.estimated_mm - r.expected_mm),
          0,
        ) / j.results.length
      : null,
  };
}
export function evaluate(module, spec, proposals, site = "fixed") {
  if (!Array.isArray(proposals) || proposals.length > 3)
    throw Error("Up to three proposals");
  const attempts = [];
  let external = null;
  const baseline = run(module, spec, site);
  for (const p of proposals) {
    if (external) throw Error("Proposal after acceptance");
    try {
      compile(module, spec, p, site);
    } catch (e) {
      attempts.push({ proposal: p, rejection: e.message, spent: 0 });
      continue;
    }
    external = run(module, spec, site, p);
    attempts.push({ proposal: p, accepted: true });
  }
  return {
    simulation: true,
    spec,
    advertised: equipment(),
    attempts,
    feedback: attempts.length ? equipment(site) : null,
    baseline: score(baseline),
    external: external ? score(external) : null,
    traces: { baseline, external },
  };
}
