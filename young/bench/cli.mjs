import { readFileSync } from "node:fs";
import { campaign, compile, capabilities } from "./campaign.mjs";
try {
  const op = process.argv[2];
  if (op === "inventory") console.log(JSON.stringify(capabilities));
  else {
    const mod = new WebAssembly.Module(
      readFileSync(new URL("engine.wasm", import.meta.url)),
    );
    const input = JSON.parse(readFileSync(0, "utf8"));
    const setup = process.argv[3]
      ? JSON.parse(readFileSync(process.argv[3], "utf8"))
      : undefined;
    if (op === "plan") console.log(JSON.stringify(compile(mod, input, setup)));
    else if (op === "run") {
      const c = campaign(mod, input, setup);
      while (["queued", "running"].includes(c.job.status)) c.lab.advance();
      console.log(JSON.stringify(c.trace()));
      if (c.job.status !== "complete") process.exitCode = 1;
    } else throw Error("Use inventory, plan or run");
  }
} catch (e) {
  console.error(JSON.stringify({ error: e.message }));
  process.exitCode = 1;
}
