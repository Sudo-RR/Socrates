"""Optional live language-model provider for the probe and critic.

Off unless SOCRATES_LIVE=1. SOCRATES_LIVE_PROVIDER chooses the service:
  gemini (default)  Google AI Studio free tier via its OpenAI-compatible
                    endpoint; needs GEMINI_API_KEY from a project WITHOUT
                    billing. Free-tier content is used to improve Google's
                    products; only synthetic arrays are sent.
  groq              OpenAI-compatible; free-plan terms unconfirmed, GROQ_API_KEY.
  anthropic         Paid Claude API; only if the maintainer authorises spend.
SOCRATES_LIVE_MODEL overrides the model name. Every prompt, response and token
count is returned for the journal; nothing is sent anywhere else. A hard cap
on calls per process (SOCRATES_LIVE_MAX_CALLS, default 20) bounds spend.
Claude Opus 5.6 requires 30-day data retention on the Anthropic organization.
"""
import json
import os
import re

MODEL = "claude-opus-5-6"
_calls = 0

PROBE_PROMPT = """You are writing a data-analysis probe for a simulated optics bench.
Return ONE python code block and nothing else of substance.
The code runs in a sandbox with only `np` (numpy), `math` and a read-only dict `data`:
  data["x"]   pixel centres in micrometres (1-D array)
  data["y"]   detector counts in ADU at those pixels
  data["dark"] ADU readings with the shutter closed (may be empty)
  data["meta"] wavelength_nm, distance_mm, separation_um, slit_um, slits, tag_deg
               (odd slits polarised at this angle, slit 0 at 0; null = none),
               analyser_deg (null = none), pitch_um, exposure_ms, dark_exposure_ms
No imports, no files, no underscores in names. Assign a dict to `result` with:
  "observables": up to 20 named finite numbers you measured (FFT peaks, envelope
      zeros, contrast, residual structure...),
  "proposals": a list of candidate intensity factors, each a dict
      {{"function": "cos"|"sinc2"|"gauss", "multiple": 1-4, "length": "a"|"d",
        "role": "term"|"envelope"}}
      meaning function(multiple * length * k) with k = pi*x/(wavelength_nm*distance_mm).
Propose only what the data support. Summary of the current best theory: {theory}
Metadata: {meta}
Data length: {n} pixels. First pixels: {head}"""


class LiveUnavailable(RuntimeError):
    pass


def _client():
    if os.environ.get("SOCRATES_LIVE") != "1":
        raise LiveUnavailable("live mode not authorised (set SOCRATES_LIVE=1)")
    global _calls
    if _calls >= int(os.environ.get("SOCRATES_LIVE_MAX_CALLS", "20")):
        raise LiveUnavailable("live call budget exhausted")
    try:
        import anthropic
    except ImportError as exc:
        raise LiveUnavailable("anthropic SDK not installed") from exc
    _calls += 1
    return anthropic.Anthropic()


OPENAI_COMPATIBLE = dict(
    gemini=("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            "GEMINI_API_KEY", "gemini-3.8-flash"),
    groq=("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b"),
)


def _budget():
    global _calls
    if os.environ.get("SOCRATES_LIVE") != "1":
        raise LiveUnavailable("live mode not authorised (set SOCRATES_LIVE=1)")
    if _calls >= int(os.environ.get("SOCRATES_LIVE_MAX_CALLS", "20")):
        raise LiveUnavailable("live call budget exhausted")
    _calls += 1


def _ask_openai_compatible(provider, prompt, max_tokens):
    import urllib.error
    import urllib.request
    url, key_name, default = OPENAI_COMPATIBLE[provider]
    key = os.environ.get(key_name)
    if not key:
        raise LiveUnavailable(f"{key_name} not set")
    _budget()
    model = os.environ.get("SOCRATES_LIVE_MODEL", default)
    body = json.dumps(dict(model=model, max_tokens=max_tokens,
                           messages=[dict(role="user", content=prompt)])).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=120) as reply:
            data = json.loads(reply.read())
    except (urllib.error.URLError, ValueError) as exc:
        raise LiveUnavailable(f"{provider} request failed: {type(exc).__name__}") from exc
    text = data["choices"][0]["message"].get("content") or ""
    return text, dict(provider=provider, model=data.get("model", model), prompt=prompt,
                      response=text, usage=data.get("usage"))


def ask(prompt, max_tokens=16000):
    provider = os.environ.get("SOCRATES_LIVE_PROVIDER", "gemini")
    if provider in OPENAI_COMPATIBLE:
        return _ask_openai_compatible(provider, prompt, min(max_tokens, 8192))
    if provider != "anthropic":
        raise LiveUnavailable(f"unknown provider {provider}")
    client = _client()
    response = client.beta.messages.create(
        model=MODEL, max_tokens=max_tokens,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": prompt}])
    if response.stop_reason == "refusal":
        raise LiveUnavailable("model declined")
    text = "".join(b.text for b in response.content if b.type == "text")
    usage = dict(input_tokens=response.usage.input_tokens,
                 output_tokens=response.usage.output_tokens)
    return text, dict(model=response.model, prompt=prompt, response=text, usage=usage,
                      stop_reason=response.stop_reason)


def probe_source(theory_summary):
    """Returns a callable for code_explorer.probe(live=...)."""
    def write(data):
        prompt = PROBE_PROMPT.format(theory=theory_summary, meta=json.dumps(data["meta"]),
                                     n=len(data["x"]),
                                     head=json.dumps(list(zip(data["x"][:8], data["y"][:8]))))
        text, transcript = ask(prompt)
        match = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
        if not match:
            raise LiveUnavailable("no code block in reply")
        return match.group(1), transcript
    return write


CRITIC_PROMPT = """You are an adversarial reviewer of a proposed synthetic optics experiment.
Rival hypotheses and their posterior: {rivals}
Proposed apparatus: {design}
Rule-critic objections already raised: {raised}
Reply with a JSON list (possibly empty) of at most 3 objects
{{"assumption": short id, "rationale": one sentence, "proposed_test": one sentence}}
naming confounds or untested alternatives the rules above missed. JSON only."""


def review(rivals, design, raised):
    """Advisory live critique. Recorded; never blocks execution or gates conclusions."""
    text, transcript = ask(CRITIC_PROMPT.format(rivals=json.dumps(rivals), design=json.dumps(design),
                                                raised=json.dumps(raised)), max_tokens=4000)
    match = re.search(r"\[.*\]", text, re.S)
    try:
        items = json.loads(match.group(0)) if match else []
    except ValueError:
        items = []
    items = [dict(assumption=str(i.get("assumption", ""))[:60],
                  rationale=str(i.get("rationale", ""))[:300],
                  proposed_test=str(i.get("proposed_test", ""))[:300])
             for i in items[:3] if isinstance(i, dict)]
    return items, transcript


def session_source(directory, theory_summary):
    """Probe code written by an interactive Claude Code session instead of an API call.

    Each request is written to <digest>.request.json; the session authors
    <digest>.py without seeing the hidden truth. Until that file exists the
    probe reports 'awaiting author' and the loop carries on without it. The
    journal labels the result as session-authored, not an autonomous API call."""
    from hashlib import sha256
    from pathlib import Path
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)

    def write(data):
        digest = sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]
        source = folder/f"{digest}.py"
        if not source.exists():
            request = dict(instructions=PROBE_PROMPT.format(
                theory=theory_summary, meta=json.dumps(data["meta"]), n=len(data["x"]),
                head=json.dumps(list(zip(data["x"][:8], data["y"][:8])))), data=data)
            (folder/f"{digest}.request.json").write_text(json.dumps(request, indent=1))
            raise LiveUnavailable(f"awaiting session author for {digest}")
        text = source.read_text()
        return text, dict(mode="session", author="interactive Claude Code session "
                          "(subscription), not an autonomous API call", request=digest,
                          prompt_sha256=sha256(text.encode()).hexdigest())
    return write
