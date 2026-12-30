import { evaluate } from "./challenge.mjs";
import { readFileSync } from "node:fs";
const module = new WebAssembly.Module(
  readFileSync(new URL("engine.wasm", import.meta.url)),
);
const result = evaluate(
  module,
  JSON.parse(readFileSync(0)),
  process.argv.slice(2).map((x) => JSON.parse(x)),
);
console.log(JSON.stringify(result));
if (!result.external?.complete) process.exitCode = 1;
