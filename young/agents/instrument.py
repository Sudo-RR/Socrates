"""Agent-facing handle to the instrument: two pipe ends, no process handle.

The instrument accepts only `capabilities` and `execute` on this channel.
Truth and the evaluator's audit travel on separate descriptors that the agent
never receives (see benchmarks/world.py and run_full_demo.launch).
"""
import json


class Instrument:
    def __init__(self, requests, replies):
        self._requests, self._replies = requests, replies

    def _ask(self, request):
        self._requests.write(json.dumps(request) + "\n")
        self._requests.flush()
        line = self._replies.readline()
        if not line:
            raise RuntimeError("instrument closed")
        return json.loads(line)

    def capabilities(self):
        return self._ask(dict(op="capabilities"))

    def execute(self, manifest):
        return self._ask(dict(op="execute", manifest=manifest))
