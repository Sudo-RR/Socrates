"""Single-user localhost workbench. No project-supplied paths or commands."""
import json
import os
import subprocess
import sys
import tempfile
from sweep import sweep
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIM = ROOT.parent / "sim"
BIN = SIM / "target/release/lab-sim"


def execute(args, data, cwd):
    result = subprocess.run(args, input=data, cwd=cwd, capture_output=True, timeout=100)
    if result.returncode:
        raise ValueError(result.stderr[-1200:].decode(errors="replace"))
    return result.stdout


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send_error(403)
        if self.path in ["/", "/ui.js", "/style.css"]:
            mime = {"/": "text/html", "/ui.js": "text/javascript", "/style.css": "text/css"}
            return self.respond((ROOT / (self.path[1:] or "index.html")).read_bytes(),
                                mime[self.path] + "; charset=utf-8")
        if self.path == "/catalog":
            return self.respond(execute([BIN, "--catalog"], b"", ROOT))
        if self.path in ["/rc", "/feedback", "/optical"]:
            return self.respond((SIM / "examples" / (self.path[1:] + ".json")).read_bytes())
        if self.path == "/part":
            return self.respond((ROOT / "part.json").read_bytes())
        self.send_error(404)

    def do_POST(self):
        if (self.headers.get("Host") != self.server.host or
                self.headers.get("Origin") != "http://" + self.server.host or
                self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1048576:
                return self.send_error(413)
            data = self.rfile.read(size)
            with tempfile.TemporaryDirectory() as tmp:
                if self.path == "/study":
                    spec = json.loads(data)
                    if not isinstance(spec, dict):
                        raise ValueError("Expected study object")
                    interpreter = (os.getenv("LAB_MEEP_PYTHON", sys.executable)
                                   if spec.get("engine") == "meep" else sys.executable)
                    execute([interpreter, ROOT / "engines.py"], data, tmp)
                    return self.respond((Path(tmp) / "result.json").read_bytes())
                if self.path == "/discovery":
                    return self.respond(execute([sys.executable, ROOT / "discovery.py"], data, tmp))
                if self.path == "/experiment":
                    return self.respond(execute([sys.executable, ROOT / "composition.py"], data, tmp))
                if self.path == "/electrothermal":
                    return self.respond(execute([sys.executable, ROOT / "electrothermal.py"], data, tmp))
                if self.path == "/circuit":
                    return self.respond(execute([sys.executable, ROOT / "circuit.py"], data, tmp))
                if self.path == "/sweep":
                    def simulate(p):
                        return json.loads(execute([BIN], json.dumps(p).encode(), tmp))
                    result = sweep(json.loads(data), simulate)
                    return self.respond(json.dumps(result, allow_nan=False).encode())
                if self.path == "/run":
                    return self.respond(execute([BIN], data, tmp))
                if self.path in ["/mesh", "/thermal", "/elastic"]:
                    execute([sys.executable, ROOT / "worker.py", self.path[1:]], data, tmp)
                    return self.respond((Path(tmp) / "result.json").read_bytes())
                self.send_error(404)
        except (KeyError, TypeError, OverflowError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
            self.respond(json.dumps({"error": str(exc)}).encode(), status=422)


if __name__ == "__main__":
    if not BIN.exists():
        sys.exit("Run cargo build --release in platform/sim first")
    server = HTTPServer(("127.0.0.1", 8731), Handler)
    server.host = "127.0.0.1:8731"
    print("http://" + server.host, flush=True)
    server.serve_forever()
