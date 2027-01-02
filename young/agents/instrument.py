"""Agent-side handle to an instrument process. Carries requests, not truth."""
import json


class Instrument:
    def __init__(self, process):
        self._process = process

    def _ask(self, request):
        self._process.stdin.write(json.dumps(request) + "\n")
        self._process.stdin.flush()
        line = self._process.stdout.readline()
        if not line:
            raise RuntimeError("instrument closed")
        return json.loads(line)

    def capabilities(self):
        return self._ask(dict(op="capabilities"))

    def execute(self, manifest):
        return self._ask(dict(op="execute", manifest=manifest))
