"""The native Anthropic provider (ISIDORE_PROVIDER=anthropic): no network, a fake client."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from isidore import llm
from isidore.llm import GenerationError


class FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.message


class FakeClient:
    def __init__(self, message):
        self.calls = []
        self.message = message
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kwargs):
        self.calls.append(kwargs)
        return FakeStream(self.message)


def message(text="# Page\n\nBody.", stop="end_turn", inp=10_000, out=2_000, cache_read=0, cache_write=0):
    usage = SimpleNamespace(input_tokens=inp, output_tokens=out, cache_read_input_tokens=cache_read,
                            cache_creation_input_tokens=cache_write)
    content = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)]
    return SimpleNamespace(content=content, stop_reason=stop, stop_details=None, usage=usage,
                           model="claude-opus-5-5")


def test_generates_with_opus_and_no_model_fallback(tmp_path):
    client = FakeClient(message())
    out = llm.generate_via_anthropic("prompt", client=client, ledger=tmp_path / "spend.json",
                                     budget_usd=10.0)
    assert out == "# Page\n\nBody."
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["messages"] == [{"role": "user", "content": "prompt"}]
    # Isidore never escalates to another model: no server-side fallback.
    assert "fallbacks" not in call and not any("fallback" in b for b in call.get("betas", []))


@pytest.mark.parametrize("stop,why", [("refusal", "refused"), ("max_tokens", "truncated")])
def test_refused_or_truncated_page_fails_closed(tmp_path, stop, why):
    client = FakeClient(message(stop=stop))
    with pytest.raises(GenerationError, match=why):
        llm.generate_via_anthropic("p", client=client, ledger=tmp_path / "s.json", budget_usd=10.0)


def test_spend_is_measured_and_the_budget_stops_before_calling(tmp_path):
    ledger = tmp_path / "spend.json"
    # Opus 5.5: $4 / MTok in, $20 / MTok out, $0.20 cache read, $5 cache write (5 min).
    client = FakeClient(message(inp=100_000, out=50_000, cache_read=1_000_000, cache_write=100_000))
    llm.generate_via_anthropic("p", client=client, ledger=ledger, budget_usd=4.5)
    spent = json.loads(ledger.read_text())["usd"]
    assert spent == pytest.approx(0.4 + 1.0 + 0.2 + 0.5)
    llm.generate_via_anthropic("p", client=client, ledger=ledger, budget_usd=4.5)
    with pytest.raises(GenerationError, match="budget"):
        llm.generate_via_anthropic("p", client=client, ledger=ledger, budget_usd=4.5)
    assert len(client.calls) == 2  # the third call never reached the API


def test_a_page_never_starts_without_room_for_its_worst_case(tmp_path):
    """The budget is checked against the most one call can cost, not only what was spent: a page
    that could overrun the cap is not started."""
    ledger = tmp_path / "spend.json"
    ledger.write_text(json.dumps({"usd": 9.8}))
    client = FakeClient(message())
    with pytest.raises(GenerationError, match="budget"):
        llm.generate_via_anthropic("p" * 40_000, client=client, ledger=ledger, budget_usd=10.0)
    assert client.calls == []


def test_client_sends_the_workspace_header_and_reads_the_key_file(tmp_path, monkeypatch):
    key = tmp_path / "anthropic.key"
    key.write_text("sk-ant-test-0000000000000000000000\n")
    monkeypatch.setenv("ISIDORE_ANTHROPIC_KEY_FILE", str(key))
    monkeypatch.setenv("ISIDORE_ANTHROPIC_WORKSPACE", "wrkspc_01TestTestTestTestTestTest")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = llm.anthropic_client()
    assert client.api_key == "sk-ant-test-0000000000000000000000"
    assert client.default_headers["anthropic-workspace-id"] == "wrkspc_01TestTestTestTestTestTest"


def test_default_generator_dispatches_to_anthropic(monkeypatch, tmp_path):
    monkeypatch.setenv("ISIDORE_PROVIDER", "anthropic")
    monkeypatch.delenv("ISIDORE_MODEL", raising=False)
    seen = {}
    monkeypatch.setattr(llm, "generate_via_anthropic", lambda prompt, **kw: seen.update(kw) or "ok")
    assert llm.default_generator()("x") == "ok"
    assert seen == {"model": "claude-opus-5-5", "effort": None}


def test_the_source_gate_sees_where_the_anthropic_provider_sends_code(monkeypatch):
    """The gate read ISIDORE_BASE_URL only: with ISIDORE_PROVIDER=anthropic it still saw the default
    localhost and would have reported 'nothing leaves this machine' while the source went to the API."""
    from isidore.pipeline import DEST_TRUSTED, source_destination
    monkeypatch.setenv("ISIDORE_PROVIDER", "anthropic")
    monkeypatch.delenv("ISIDORE_BASE_URL", raising=False)
    assert source_destination() == (DEST_TRUSTED, "api.anthropic.com")


def test_sonnet_at_medium_effort_is_priced_and_configured(tmp_path, monkeypatch):
    """Operator's choice 2026-12-12: Sonnet 5.5 at medium effort. Its own prices drive the cap
    ($2 / $10 per MTok, $0.10 cache read, $2.50 cache write)."""
    ledger = tmp_path / "spend.json"
    client = FakeClient(message(inp=100_000, out=50_000, cache_read=1_000_000, cache_write=100_000))
    llm.generate_via_anthropic("p", model="claude-sonnet-5-5", effort="medium", client=client,
                               ledger=ledger, budget_usd=20.0)
    assert client.calls[0]["model"] == "claude-sonnet-5-5"
    assert client.calls[0]["output_config"] == {"effort": "medium"}
    assert json.loads(ledger.read_text())["usd"] == pytest.approx(0.2 + 0.5 + 0.1 + 0.25)
    monkeypatch.setenv("ISIDORE_PROVIDER", "anthropic")
    monkeypatch.setenv("ISIDORE_MODEL", "claude-sonnet-5-5")
    monkeypatch.setenv("ISIDORE_EFFORT", "medium")
    seen = {}
    monkeypatch.setattr(llm, "generate_via_anthropic", lambda prompt, **kw: seen.update(kw) or "ok")
    llm.default_generator()("x")
    assert seen == {"model": "claude-sonnet-5-5", "effort": "medium"}
