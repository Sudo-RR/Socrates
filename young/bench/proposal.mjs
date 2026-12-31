// One fixed host intent, up to three data-only attempts, one committed run.
import { createInterface } from "node:readline";
import { readFileSync } from "node:fs";
import { trial, intent } from "./trial.mjs";
import { inventory } from "./campaign.mjs";
const module = new WebAssembly.Module(
  readFileSync(new URL("engine.wasm", import.meta.url)),
);
const emit = (x) => console.log(JSON.stringify(x));
emit({
  simulation: true,
  intent,
  inventory,
  fields: ["power", "divisor", "ms", "setup?"],
  maxAttempts: 3,
});
const attempts = [];
process.exitCode = 1;
for await (const line of createInterface({ input: process.stdin })) {
  let result;
  try {
    const data = JSON.parse(line);
    result = trial(module, intent, data);
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    result = {
      status: "blocked",
      flags: ["invalid-json"],
      spent: 0,
      steps: [],
    };
  }
  attempts.push(result);
  const done =
    result.status !== "blocked" || result.spent > 0 || attempts.length === 3;
  if (done) {
    emit({ attempts });
    if (result.status === "complete") process.exitCode = 0;
    break;
  }
  emit({
    status: result.status,
    flags: result.flags,
    spent: result.spent,
    remaining: 3 - attempts.length,
  });
}
