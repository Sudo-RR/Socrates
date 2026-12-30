import { campaign } from "./campaign.mjs";
// Replay is safe only for the seeded simulator. Never replay hardware commands.
export function recoverable(module, input) {
  const spec = structuredClone(input);
  let current = campaign(module, spec),
    prior = null,
    tick = 0,
    fault = null;
  function advance(disconnect = false) {
    if (!["queued", "running"].includes(current.job.status))
      throw Error("Terminal run");
    tick++;
    if (disconnect) current.lab.devices.get("detector").online = false;
    current.lab.advance();
    if (disconnect && !prior) {
      fault = tick;
      const remaining = spec.budget_detected - current.job.spent;
      if (remaining >= spec.batch * spec.wavelengths_nm.length) {
        prior = current.trace();
        current = campaign(
          module,
          { ...spec, budget_detected: remaining },
          undefined,
          { site: "fixed", validFor: remaining },
        );
      }
    }
  }
  function snapshot() {
    const active = current.trace();
    return structuredClone({
      version: 1,
      spec,
      tick,
      fault,
      prior,
      active,
      spent: (prior?.job.spent ?? 0) + active.job.spent,
    });
  }
  return {
    advance,
    get current() {
      return current;
    },
    snapshot,
    get status() {
      return current.job.status;
    },
  };
}
export function restore(module, record) {
  if (
    record.version !== 1 ||
    !Number.isInteger(record.tick) ||
    record.tick < 0 ||
    record.tick > 2200
  )
    throw Error("Invalid checkpoint");
  const c = recoverable(module, record.spec);
  for (let i = 1; i <= record.tick; i++)
    c.advance(
      i === record.fault ||
        (i === record.tick && record.prior && !record.active.online.detector),
    );
  if (JSON.stringify(c.snapshot()) !== JSON.stringify(record))
    throw Error("Replay mismatch");
  return c;
}
