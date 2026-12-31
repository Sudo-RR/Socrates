import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
const digest = (data) => createHash("sha256").update(data).digest("hex");
const local = (path) => new URL(path, import.meta.url);
export function identity() {
  const files = [
    "engine.wasm",
    "Interferometer.lean",
    "bundle.js",
    "../lean-toolchain",
    "../lakefile.toml",
    "study.mjs",
    "record.mjs",
    "campaign.mjs",
    "../../platform/project.mjs",
    "../../eac/runtime.mjs",
    ...readdirSync(local("../theory/"))
      .filter((x) => x.endsWith(".lean"))
      .sort()
      .map((x) => "../theory/" + x),
  ];
  return digest(
    JSON.stringify(
      files.map((path) => [path, digest(readFileSync(local(path)))]),
    ),
  );
}
