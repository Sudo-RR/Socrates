#!/bin/sh
set -eu
cd "$(dirname "$0")"
rustc --edition=2021 --target wasm32-unknown-unknown -O -C strip=symbols --crate-type cdylib engine.rs -o engine.wasm
node_modules/.bin/esbuild app.js --bundle --minify --loader:.wasm=binary --loader:.lean=text --outfile=bundle.js
build_id=$(node --input-type=module -e 'import { identity } from "./build-id.mjs"; console.log(identity())')
python3 - "$build_id" <<'PY'
from pathlib import Path
import json, base64, sys
sys.path.insert(0, str(Path("..").resolve()))
from explorer import demo
from handover import freeze
packet = freeze()
design = packet["packet"]["candidate"]["design"]
landscape = base64.b64encode(demo(packet).encode()).decode()
build = sys.argv[1]
css = Path("bench.css").read_text() + "\n" + Path("studio.css").read_text() + "\n" + Path("assembly.css").read_text() + "\n" + Path("coupled.css").read_text()
licenses = []
for family, package, face in [
    ("Plex", "@fontsource-variable/ibm-plex-sans", "wght"),
    ("PlexMono", "@fontsource/ibm-plex-mono", "400"),
]:
    root = Path("node_modules") / package
    font = root / "files" / f"{root.name}-latin-{face}-normal.woff2"
    encoded = base64.b64encode(font.read_bytes()).decode()
    css = css.replace(f"__{family}__", encoded)
    licenses.append((root / "LICENSE").read_text())
lean = {p.name:p.read_text() for p in sorted(Path("../theory").glob("*.lean"))}
Path("young-lab.html").write_text(Path("index.html").read_text().replace("LANDSCAPE_BASE64", landscape).replace("<!--COUPLED-->",Path("coupled.html").read_text()).replace("<!--ASSEMBLY-->",Path("assembly.html").read_text()).replace("<!--STUDIO-->",Path("studio.html").read_text()).replace("BUILD_ID",build).replace("/*LEAN*/",json.dumps(lean).replace("<",r"\u003c")).replace("/*THEME*/",css).replace("/*BUNDLE*/",Path("bundle.js").read_text().replace("</script","<\\/script")))
with Path("young-lab.html").open("a") as f:
    f.write("\n<!-- IBM Plex\n"+"\n".join(licenses)+"\n-->")
    f.write("\n<!-- Three.js\n"+Path("node_modules/three/LICENSE").read_text()+"\n-->")
source = Path("young-lab.html").read_text()
fonts = css.split(":root", 1)[0]
Path("physical-lab.html").write_text(Path("pack.html").read_text().replace("/*FONTS*/", fonts).replace("PACK_DESIGN", json.dumps(design)).replace("PACK_SOURCE", json.dumps(source).replace("<", r"\u003c")))
PY

python3 observatory/build.py
