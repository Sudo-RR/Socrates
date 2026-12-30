import { readFileSync, writeFileSync, renameSync, existsSync } from "node:fs";
import { recoverable, restore } from "./recovery.mjs";
const module = new WebAssembly.Module(
  readFileSync(new URL("engine.wasm", import.meta.url)),
);
const [file, limit = "2200", fault = "0"] = process.argv.slice(2);
if (
  !file ||
  !Number.isSafeInteger(+limit) ||
  +limit < 1 ||
  !Number.isSafeInteger(+fault) ||
  +fault < 0
)
  throw Error("Expected checkpoint path, tick limit and optional fault tick");
const c = existsSync(file)
  ? restore(module, JSON.parse(readFileSync(file)))
  : recoverable(module, JSON.parse(readFileSync(0)));
for (let n = 0; n < +limit && ["queued", "running"].includes(c.status); n++) {
  c.advance(c.snapshot().tick + 1 === +fault);
  writeFileSync(file + ".tmp", JSON.stringify(c.snapshot()), { flush: true });
  renameSync(file + ".tmp", file);
}
console.log(JSON.stringify({ status: c.status, spent: c.snapshot().spent }));
if (c.status === "stopped") process.exitCode = 1;
