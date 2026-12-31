import { identity } from "./build-id.mjs";
import { createInterface } from "node:readline";
import { readFileSync } from "node:fs";
import { challenge, replay } from "./record.mjs";
const read = (name) => readFileSync(new URL(name, import.meta.url));
const module = new WebAssembly.Module(read("engine.wasm"));
const build = read("young-lab.html")
  .toString()
  .match(/data-build="([a-f0-9]{64})"/)[1];
if (build !== identity())
  throw Error("Study build changed. Rebuild before replay.");
const send = (x) => console.log(JSON.stringify(x));
const [mode, file] = process.argv.slice(2);
if (mode === "replay") {
  const r = replay(module, JSON.parse(readFileSync(file)), build);
  send({
    matched: true,
    origin: r.origin,
    outcome: r.outcome,
    spent: r.trace.job.spent,
  });
} else if (mode === "challenge") {
  const agent = challenge(
    module,
    JSON.parse(file ? readFileSync(file) : read("objective.json")),
    build,
  );
  send(agent.intro);
  for await (const line of createInterface({ input: process.stdin })) {
    let proposal = null;
    try {
      if (line.length <= 4096) proposal = JSON.parse(line);
    } catch {}
    const reply = agent.propose(proposal);
    send(reply);
    if (!reply.remaining) break;
  }
  send(agent.report());
} else throw Error("Expected challenge [objective.json] or replay record.json");
