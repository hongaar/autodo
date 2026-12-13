"""Turns a chosen model into its provider, and lists a service's models (design D1)."""

from __future__ import annotations

from autodo.adapters.llm.models import exchange_code, list_models
from autodo.adapters.llm.sdk import AnthropicProvider, OpenAICompatible
from autodo.ports.llm import LlmProvider, ModelInfo, ProviderKind, Service, Target


class SdkFactory:
    def provider(self, target: Target, timeout_s: float) -> LlmProvider:
        if ProviderKind(target.kind) is ProviderKind.ANTHROPIC:
            return AnthropicProvider(target.base_url, target.model_id, target.api_key, timeout_s)
        return OpenAICompatible(target.base_url, target.model_id, target.api_key, timeout_s)

    def list_models(self, service: Service, timeout_s: float) -> list[ModelInfo]:
        return list_models(service, timeout_s)

    def exchange_code(self, base_url: str, code: str, verifier: str, timeout_s: float) -> str:
        return exchange_code(base_url, code, verifier, timeout_s)
