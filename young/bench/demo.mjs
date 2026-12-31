import { readFileSync } from "node:fs";
import { trial, examples } from "./trial.mjs";
const module = new WebAssembly.Module(
  readFileSync(new URL("engine.wasm", import.meta.url)),
);
const attempts = process.argv.includes("--stdin")
  ? [JSON.parse(readFileSync(0))]
  : examples;
for (const { request, proposal } of attempts)
  console.log(JSON.stringify(trial(module, request, proposal)));
