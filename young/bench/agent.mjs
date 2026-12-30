import { createInterface } from "node:readline";
import { readFileSync } from "node:fs";
import { evaluate } from "./challenge.mjs";
import { equipment } from "./campaign.mjs";
const module = new WebAssembly.Module(
  readFileSync(new URL("engine.wasm", import.meta.url)),
);
const spec = JSON.parse(readFileSync(process.argv[2]));
const send = (x) => console.log(JSON.stringify(x));
const proposals = [];
send({ spec, inventory: equipment(), maxAttempts: 3 });
process.exitCode = 1;
for await (const line of createInterface({ input: process.stdin })) {
  try {
    proposals.push(JSON.parse(line));
  } catch {
    send({ error: "Expected JSON" });
    break;
  }
  const report = evaluate(module, spec, proposals);
  if (report.external || proposals.length === 3) {
    send(report);
    if (report.external?.complete) process.exitCode = 0;
    break;
  }
  send({
    attempt: report.attempts.at(-1),
    inventory: report.feedback,
    remaining: 3 - proposals.length,
  });
}
