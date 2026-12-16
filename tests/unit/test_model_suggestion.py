"""The model First run picks as a good start (CFG-025.d)."""

from __future__ import annotations

import pytest

from autodo.core.llm.suggest import suggested_model


@pytest.mark.spec("CFG-025.d")
def test_the_newest_haiku_at_anthropic() -> None:
    listed = ["claude-fable-5-2", "claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-5"]
    assert suggested_model("anthropic", listed) == "claude-haiku-5-5"
    assert suggested_model("anthropic", ["claude-haiku-4-5-20251001", "claude-opus-5-5"]) is None


@pytest.mark.spec("CFG-025.d")
def test_the_newest_luna_at_openai() -> None:
    listed = ["gpt-5.6-luna", "gpt-6-sol", "gpt-6-luna", "gpt-6-luna-20260922"]
    assert suggested_model("openai_compatible", listed) == "gpt-6-luna"
    assert suggested_model("openai_compatible", ["qwen3", "llama"]) is None
    assert suggested_model("openrouter", listed) is None
