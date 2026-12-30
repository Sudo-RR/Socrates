// No instrument names or physics in the scheduler. One shared resource pool per lab.
export class Lab {
  constructor(resources) {
    this.devices = new Map(
      resources.map((id) => [id, { online: true, owner: null }]),
    );
    this.jobs = new Map();
    this.tick = 0;
  }
  submit(id, steps, budget, driver) {
    if (
      !id ||
      this.jobs.has(id) ||
      !Number.isSafeInteger(budget) ||
      budget < 1 ||
      !steps.length
    )
      throw Error("Invalid job");
    const graph = structuredClone(steps);
    const ids = new Set(graph.map((s) => s.id));
    if (ids.size !== graph.length) throw Error("Duplicate step");
    for (const s of graph) {
      if (!s.id || !s.uses.length || s.uses.some((r) => !this.devices.has(r)))
        throw Error("Unknown resource");
      s.status = "waiting";
    }
    const seen = new Set();
    while (seen.size < graph.length) {
      const next = graph.find(
        (s) => !seen.has(s.id) && s.after.every((k) => seen.has(k)),
      );
      if (!next) throw Error("Cycle or missing dependency");
      seen.add(next.id);
    }
    const job = {
      id,
      resources: [...new Set(graph.flatMap((s) => s.uses))],
      graph,
      budget,
      spent: 0,
      status: "queued",
      events: [],
      results: [],
    };
    this.jobs.set(id, { job, driver });
    return job;
  }
  release(job, s) {
    for (const r of s.uses) {
      const d = this.devices.get(r);
      if (d.owner === s) d.owner = null;
    }
  }
  stop(id, reason = "cancelled") {
    const pair = this.jobs.get(id);
    if (!pair || !["queued", "running"].includes(pair.job.status)) return;
    const { job, driver } = pair;
    for (const s of job.graph)
      if (s.status === "running") {
        this.release(job, s);
        s.status = "aborted";
      }
    job.status = "stopped";
    job.events.push({ tick: this.tick, reason });
    this.free(job);
    driver.stop?.();
  }
  free(job) {
    for (const d of this.devices.values()) if (d.lease === job) d.lease = null;
  }
  advance() {
    this.tick++;
    for (const { job, driver } of this.jobs.values()) {
      if (!["queued", "running"].includes(job.status)) continue;
      const pool = job.resources.map((r) => this.devices.get(r));
      if (pool.some((d) => d.lease && d.lease !== job)) continue;
      if (pool.some((d) => !d.online)) {
        this.stop(
          job.id,
          "Offline: " +
            job.resources.filter((_, i) => !pool[i].online).join(","),
        );
        continue;
      }
      pool.forEach((d) => (d.lease = job));
      const done = new Set(
        job.graph.filter((s) => s.status === "done").map((s) => s.id),
      );
      for (const s of job.graph) {
        if (s.status === "done" || !s.after.every((id) => done.has(id)))
          continue;
        const devices = s.uses.map((id) => this.devices.get(id));
        if (devices.some((d) => d.owner && d.owner !== s)) continue;
        try {
          if (devices.some((d) => !d.online)) throw Error("Instrument offline");
          if (s.status === "waiting") {
            devices.forEach((d) => (d.owner = s));
            job.status = s.status = "running";
            job.events.push({ tick: this.tick, start: s.id });
          }
          const charge = (n) => {
            if (!Number.isSafeInteger(n) || n < 0 || n > job.budget - job.spent)
              throw Error("Budget exceeded");
            job.spent += n;
          };
          if (driver.step(s, job, charge)) {
            s.status = "done";
            this.release(job, s);
            job.events.push({
              tick: this.tick,
              finish: s.id,
              spent: job.spent,
            });
          }
        } catch (e) {
          this.stop(job.id, e.message);
          break;
        }
      }
      if (job.graph.every((s) => s.status === "done")) {
        job.status = "complete";
        this.free(job);
        driver.stop?.();
      }
    }
  }
}
