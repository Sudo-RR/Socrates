#!/bin/sh
set -eu
cd "$(dirname "$0")"
rustc --edition=2021 --target wasm32-unknown-unknown -O -C strip=symbols --crate-type cdylib engine.rs -o engine.wasm
node_modules/.bin/esbuild app.js --bundle --minify --loader:.wasm=binary --outfile=bundle.js
python3 - <<'PY'
from pathlib import Path
import json
lean = {p.name:p.read_text() for p in sorted(Path("../theory").glob("*.lean"))}
Path("young-lab.html").write_text(Path("index.html").read_text().replace("/*LEAN*/",json.dumps(lean).replace("<",r"\u003c")).replace("/*THEME*/",Path("bench.css").read_text()).replace("/*BUNDLE*/",Path("bundle.js").read_text().replace("</script","<\\/script")))
with Path("young-lab.html").open("a") as f:
    f.write("\n<!-- Three.js\n"+Path("node_modules/three/LICENSE").read_text()+"\n-->")
PY
