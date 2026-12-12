"""Single-provider LLM client (OpenAI-compatible), fail-closed by design.

One model, temperature 0, one timeout. There is deliberately NO model fallback: if the
configured provider fails, the run fails — it never silently escalates to a different
(possibly paid) model. Point it at ANY OpenAI-compatible endpoint via ISIDORE_BASE_URL:
a local server (llama.cpp, vLLM, Ollama, LM Studio) or a hosted API (OpenAI, OpenRouter,
Together, Groq, ...). Isidore has no preferred provider — the default is only the
conventional local-server address for convenience, not an endorsement.

Environment:
  ISIDORE_BASE_URL  OpenAI-compatible base URL; default {DEFAULT_BASE_URL}
                    (the common local-server port — override for any hosted API)
  ISIDORE_MODEL     required for --execute; the model id as your endpoint names it
  ISIDORE_API_KEY   optional (Bearer token), needed by most hosted APIs
  ISIDORE_TIMEOUT_S optional, default 300

Native Claude API (ISIDORE_PROVIDER=anthropic, official `anthropic` SDK, optional dependency):
  ISIDORE_ANTHROPIC_KEY_FILE  0600 file holding the key (or ANTHROPIC_API_KEY)
  ISIDORE_ANTHROPIC_WORKSPACE wrkspc_ id, required for an organization-scoped key
  ISIDORE_BUDGET_USD          required: hard cap, enforced per call against a ledger
                              (~/.config/isidore/anthropic-spend.json)
  ISIDORE_MODEL               optional, default claude-opus-5-5 (priced: opus-5-5, sonnet-5-5)
  ISIDORE_EFFORT              optional: low | medium | high | xhigh | max
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

# The de-facto local OpenAI-compatible server port. Not provider-specific: several local
# runtimes bind it. Override ISIDORE_BASE_URL for any hosted API.
DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_TIMEOUT_S = 300


class GenerationError(RuntimeError):
    """The provider failed. No retry with a different model — fail closed."""


def build_request(base_url: str, model: str, prompt: str,
                  api_key: str | None) -> urllib.request.Request:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "stream": False,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (isidore-wiki)"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", data=body, headers=headers, method="POST")


def generate(prompt: str, *, base_url: str, model: str, api_key: str | None = None,
             timeout_s: int = DEFAULT_TIMEOUT_S) -> str:
    request = build_request(base_url, model, prompt, api_key)
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as resp:  # noqa: S310
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise GenerationError(f"provider unreachable ({base_url}): {exc}") from exc
    try:
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise GenerationError(
            f"response missing choices[0].message.content: {str(payload)[:300]}") from exc


CLI_PROVIDER = "claude-cli"
CLI_COMMAND = "claude"


def generate_via_cli(prompt: str, *, model: str, timeout_s: int = DEFAULT_TIMEOUT_S) -> str:
    """Generate through the local Claude Code CLI in headless mode, over the user's own session.

    Why this exists: a hosted endpoint means handing your source code to whoever runs it, and a FREE
    endpoint usually means handing it to a training set — measured on 2026-07-26, when a free tier
    that trains by default received 87 prompts of private source before anyone checked the setting.
    Routing through the CLI keeps the compile inside a subscription the user already has and already
    trusts, at the cost of the weekly cap rather than the cost of confidentiality.

    The prompt goes on STDIN, never in argv: a page prompt runs to tens of thousands of characters
    and Windows caps a command line at 32767, so passing it as an argument works in testing and then
    truncates or fails on a real page.
    """
    import shutil
    import subprocess

    # `shutil.which`, not the bare name: on Windows the npm install is a `claude.CMD` shim, and
    # CreateProcess does not apply PATHEXT the way a shell does — so `subprocess([...])` reports "not
    # on PATH" for a command the shell finds instantly. Same trap that broke the Codex adapter once.
    exe = shutil.which(CLI_COMMAND)
    if exe is None:
        raise GenerationError(
            f"{CLI_COMMAND!r} is not on PATH. Install Claude Code, or unset "
            f"ISIDORE_PROVIDER={CLI_PROVIDER} to use an OpenAI-compatible endpoint.")
    try:
        proc = subprocess.run(
            [exe, "-p", "--model", model], input=prompt, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout_s, shell=False)
    except subprocess.TimeoutExpired as exc:
        raise GenerationError(f"{CLI_COMMAND} timed out after {timeout_s}s") from exc

    text = (proc.stdout or "").strip()
    if proc.returncode != 0 or not text:
        detail = (proc.stderr or "").strip() or text or f"exit {proc.returncode}"
        raise GenerationError(f"{CLI_COMMAND} failed: {detail[:300]}")
    # The CLI reports an expired session on STDOUT with exit 0, so a healthy-looking run can carry an
    # auth failure as its "answer". Caught by probing it: the page would have been written from it.
    if "Failed to authenticate" in text or "OAuth access token has expired" in text:
        raise GenerationError(
            f"{CLI_COMMAND} is not authenticated (its OAuth token has expired). Run `claude login` "
            f"and retry — nothing was generated.")
    return text


ANTHROPIC_PROVIDER = "anthropic"
ANTHROPIC_DEFAULT_MODEL = "claude-opus-5-5"
ANTHROPIC_MAX_TOKENS = 16_000
# USD per million tokens: input, output, cache read, cache write (5 min). Opus 5.5 list prices.
ANTHROPIC_PRICES = {"claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
                    "claude-sonnet-5-5": (2.0, 10.0, 0.10, 2.50)}
EFFORTS = ("low", "medium", "high", "xhigh", "max")
DEFAULT_LEDGER = "~/.config/isidore/anthropic-spend.json"


def anthropic_client():
    """The official SDK client. The key comes from ISIDORE_ANTHROPIC_KEY_FILE (a 0600 file, so it never
    sits in the environment of every child process) or ANTHROPIC_API_KEY; an organization-scoped key
    also needs ISIDORE_ANTHROPIC_WORKSPACE (the Console's wrkspc_ id)."""
    import anthropic
    from pathlib import Path

    key = None
    key_file = os.environ.get("ISIDORE_ANTHROPIC_KEY_FILE")
    if key_file:
        key = Path(key_file).expanduser().read_text(encoding="utf-8").strip()
    headers = {}
    workspace = os.environ.get("ISIDORE_ANTHROPIC_WORKSPACE", "").strip()
    if workspace:
        headers["anthropic-workspace-id"] = workspace
    return anthropic.Anthropic(api_key=key, default_headers=headers or None,
                               timeout=float(os.environ.get("ISIDORE_TIMEOUT_S", DEFAULT_TIMEOUT_S)))


def _cost(model: str, usage) -> float:
    pin, pout, pread, pwrite = ANTHROPIC_PRICES[model]
    g = lambda name: getattr(usage, name, 0) or 0  # noqa: E731
    return (g("input_tokens") * pin + g("output_tokens") * pout + g("cache_read_input_tokens") * pread
            + g("cache_creation_input_tokens") * pwrite) / 1_000_000


def generate_via_anthropic(prompt: str, *, model: str = ANTHROPIC_DEFAULT_MODEL, effort: str | None = None,
                           client=None, ledger=None, budget_usd: float | None = None) -> str:
    """One page through the Claude API, with a hard spending cap.

    Fail-closed like the rest of this module: one model, no server-side fallback to another one, a
    refused or truncated answer raises instead of becoming a page. Every call's measured cost is added
    to a ledger, and a call is not started unless its worst case still fits the budget.
    """
    from pathlib import Path

    if effort is not None and effort not in EFFORTS:
        raise GenerationError(f"ISIDORE_EFFORT must be one of {', '.join(EFFORTS)}, not {effort!r}")
    if model not in ANTHROPIC_PRICES:
        raise GenerationError(f"no price known for {model!r}: the budget could not be enforced")
    ledger = Path(ledger or DEFAULT_LEDGER).expanduser()
    budget = budget_usd if budget_usd is not None else float(os.environ.get("ISIDORE_BUDGET_USD", "0"))
    if budget <= 0:
        raise GenerationError("ISIDORE_BUDGET_USD is not set: a paid provider needs a spending cap")
    spent = json.loads(ledger.read_text(encoding="utf-8"))["usd"] if ledger.exists() else 0.0
    pin, pout, _, pwrite = ANTHROPIC_PRICES[model]
    # Worst case: every prompt character a token written to cache, the whole output budget used.
    worst = (len(prompt) * max(pin, pwrite) + ANTHROPIC_MAX_TOKENS * pout) / 1_000_000
    if spent + worst > budget:
        raise GenerationError(f"budget: ${spent:.2f} spent of ${budget:.2f}; this page could cost "
                              f"up to ${worst:.2f}, so it was not started")
    client = client or anthropic_client()
    extra = {"output_config": {"effort": effort}} if effort else {}
    try:
        with client.beta.messages.stream(model=model, max_tokens=ANTHROPIC_MAX_TOKENS,
                                         messages=[{"role": "user", "content": prompt}], **extra) as stream:
            msg = stream.get_final_message()
    except Exception as exc:  # the SDK's errors: network, auth, rate limit
        raise GenerationError(f"anthropic: {type(exc).__name__}: {str(exc)[:300]}") from exc
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps({"usd": spent + _cost(model, msg.usage)}), encoding="utf-8")
    if msg.stop_reason == "refusal":
        raise GenerationError("anthropic refused this page; nothing was written")
    if msg.stop_reason == "max_tokens":
        raise GenerationError(f"anthropic: page truncated at {ANTHROPIC_MAX_TOKENS} tokens; nothing was written")
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    if not text:
        raise GenerationError("anthropic returned no text")
    return text


def default_generator():
    """Build the env-configured generator. Fails closed if no model is set."""
    model = os.environ.get("ISIDORE_MODEL", "")
    if os.environ.get("ISIDORE_PROVIDER", "").strip().lower() == ANTHROPIC_PROVIDER:
        chosen = model or ANTHROPIC_DEFAULT_MODEL
        effort = os.environ.get("ISIDORE_EFFORT", "").strip().lower() or None
        return lambda prompt: generate_via_anthropic(prompt, model=chosen, effort=effort)
    if os.environ.get("ISIDORE_PROVIDER", "").strip().lower() == CLI_PROVIDER:
        if not model:
            raise GenerationError(
                f"ISIDORE_PROVIDER={CLI_PROVIDER} needs ISIDORE_MODEL (e.g. 'sonnet' or 'haiku').")
        timeout_s = int(os.environ.get("ISIDORE_TIMEOUT_S", str(DEFAULT_TIMEOUT_S)))
        return lambda prompt: generate_via_cli(prompt, model=model, timeout_s=timeout_s)

    base_url = os.environ.get("ISIDORE_BASE_URL", DEFAULT_BASE_URL)
    if not model:
        raise GenerationError(
            "ISIDORE_MODEL is not set. Set it to the model id your endpoint exposes, and "
            "ISIDORE_BASE_URL to any OpenAI-compatible endpoint (local server or hosted API).")
    api_key = os.environ.get("ISIDORE_API_KEY") or None
    timeout_s = int(os.environ.get("ISIDORE_TIMEOUT_S", str(DEFAULT_TIMEOUT_S)))

    def _generate(prompt: str) -> str:
        return generate(prompt, base_url=base_url, model=model, api_key=api_key,
                        timeout_s=timeout_s)

    return _generate
