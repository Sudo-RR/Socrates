// Synthetic evidence only. This compares repeatability and has no proof authority.
import { canonical, request, draft, editStudy } from "./study.mjs";
import { campaign, compile, equipment } from "./campaign.mjs";
const serialized = (x) => canonical(JSON.parse(JSON.stringify(x)));
export function outcome(job) {
  if (job.status !== "complete") return "Interrupted";
  return job.results.length &&
    job.results.every((x) => x.reason === "threshold")
    ? "Peak targets met"
    : "Peak target missed";
}
export function capture(module, study, trace, build) {
  const review = request(module, study);
  if (
    !trace.simulation ||
    serialized(trace.spec) !== serialized(study.objective) ||
    serialized(trace.plan) !== serialized(review.plan)
  )
    throw Error("Trace belongs to a different study");
  if (!["stopped", "complete"].includes(trace.job.status))
    throw Error("Run still active");
  return structuredClone({
    format: "young.record/1",
    origin: "synthetic",
    build,
    review,
    trace,
    outcome: outcome(trace.job),
  });
}
export function simulate(module, study, build) {
  const { plan } = request(module, study);
  const session = campaign(module, study.objective, plan.setup);
  for (
    let n = 0;
    n < 1100 && ["queued", "running"].includes(session.job.status);
    n++
  )
    session.lab.advance();
  return capture(module, study, session.trace(), build);
}
export function replay(module, record, build) {
  if (
    record?.format !== "young.record/1" ||
    record.origin !== "synthetic" ||
    !build ||
    record.build !== build
  )
    throw Error("Wrong origin, format or simulator build");
  if (record.trace?.job?.status !== "complete")
    throw Error("Interrupted run retained for inspection only");
  const repeated = simulate(module, record.review.study, build);
  if (serialized(repeated) !== serialized(record))
    throw Error("Replay mismatch in study, plan, claims or measurements");
  return repeated;
}
// An external planner can only change the four geometry fields. The host owns intent.
export function challenge(module, objective, build) {
  const fixed = structuredClone(objective);
  const baseline = draft(fixed, compile(module, fixed).setup);
  const reference = simulate(module, baseline, build);
  let count = 0;
  const attempts = [];
  return {
    intro: {
      objective: structuredClone(fixed),
      inventory: equipment(),
      maxAttempts: 3,
      mode: "synthetic",
    },
    propose(setup) {
      if (count === 3) throw Error("Proposal limit reached");
      count++;
      try {
        const candidate = editStudy(baseline, (d) => {
          d.setup = structuredClone(setup);
        });
        const record = simulate(module, candidate, build);
        const summary = {
          outcome: record.outcome,
          spent: record.trace.job.spent,
          peaks: record.trace.job.results.map((r) => Math.max(...r.bins)),
        };
        attempts.push({ setup: structuredClone(setup), ...summary });
        return { remaining: 3 - count, summary, record };
      } catch (e) {
        attempts.push({ rejected: e.message });
        return { remaining: 3 - count, rejected: e.message };
      }
    },
    report: () =>
      structuredClone({
        reference,
        attempts,
        policy:
          "Independent synthetic trials, identical objective, seed and per-trial cap. No claim of general superiority.",
      }),
  };
}
