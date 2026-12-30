import { readFileSync } from "node:fs";
import { review } from "./evidence.mjs";
import { compile } from "./campaign.mjs";
try {
  const read = (p) => JSON.parse(readFileSync(p));
  const [objective, setup] = process.argv.slice(2).map(read);
  const mod = new WebAssembly.Module(
    readFileSync(new URL("engine.wasm", import.meta.url)),
  );
  const binding = compile(mod, objective, setup);
  console.log(
    JSON.stringify(review(objective, binding.setup, read(0)), null, 2),
  );
} catch (e) {
  console.error(JSON.stringify({ error: e.message }));
  process.exitCode = 1;
}
