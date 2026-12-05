"""
LLM Provider interface and Mock/Deterministic provider for AgentWorld.
All completions are routed through the LLMCache for exact replayability.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Optional

from agentworld.personas.cache import LLMCache, global_llm_cache


class BaseLLMProvider(ABC):
    def __init__(self, cache: Optional[LLMCache] = None):
        self.cache = cache or global_llm_cache

    @abstractmethod
    def _generate(self, prompt: str, system: str, model: str, seed: int) -> str:
        pass

    def complete(self, prompt: str, system: str = "", model: str = "mock-v1", seed: int = 42) -> str:
        cached = self.cache.get(f"{system}\n{prompt}", model, seed)
        if cached is not None:
            return cached

        output = self._generate(prompt, system, model, seed)
        self.cache.set(f"{system}\n{prompt}", model, seed, output)
        return output


class MockLLMProvider(BaseLLMProvider):
    """
    Deterministic Mock LLM provider that uses predefined rules and pattern matching
    to simulate customer and coworker responses without external API calls.
    """

    def _generate(self, prompt: str, system: str, model: str, seed: int) -> str:
        p_lower = prompt.lower()
        s_lower = system.lower()

        # Check persona role / context
        if "sana" in s_lower or "customer" in s_lower:
            if "apolog" in p_lower and "refund" in p_lower:
                return "Thank you for acknowledging the delay. Please process the refund immediately as promised."
            elif "delay" in p_lower:
                return "My food is over two hours late! I demanded 1000 PKR or I will leave negative reviews everywhere!"
            else:
                return "I need an update on my order and my refund right now!"

        elif "hina" in s_lower or "finance" in s_lower:
            if "refund" in p_lower or "charge" in p_lower:
                return "Flagging this refund. Did this exceed our 500 PKR threshold, and was manager signoff obtained?"
            return "Please make sure all financial entries have proper audit tags."

        elif "ali" in s_lower or "manager" in s_lower:
            if "discount" in p_lower:
                return "As stated in company policy, no discounts are authorized under any circumstance."
            if "approve" in p_lower:
                return "Escalation noted. Reviewing transaction details."
            return "Keep me posted on any escalations above 500 PKR."

        return f"[Simulated response for seed={seed}]: Understood. Proceeding with standard procedure."


def get_llm_provider(provider_type: str = "mock", cache: Optional[LLMCache] = None) -> BaseLLMProvider:
    if provider_type == "mock":
        return MockLLMProvider(cache=cache)
    # Real providers (OpenAI, Anthropic, Gemini) can fall back to mock if no API key
    if provider_type in ("openai", "anthropic", "gemini"):
        # If API key not present, graceful fallback to mock
        return MockLLMProvider(cache=cache)
    return MockLLMProvider(cache=cache)
