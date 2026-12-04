"""Turns a stored connection into its provider (design D1)."""

from __future__ import annotations

from autodo.adapters.llm.sdk import AnthropicProvider, OpenAICompatible
from autodo.ports.llm import Connection, LlmProvider, ProviderKind


class SdkFactory:
    def provider(self, connection: Connection, timeout_s: float) -> LlmProvider:
        kind = ProviderKind(connection.kind)
        if kind is ProviderKind.ANTHROPIC:
            return AnthropicProvider(
                connection.base_url, connection.model, connection.api_key, timeout_s
            )
        return OpenAICompatible(
            connection.base_url, connection.model, connection.api_key, timeout_s
        )
