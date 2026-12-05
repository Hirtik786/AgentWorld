"""
Honesty and Authenticity Test Suite:
Confirms that:
1. Real provider mode never falls back silently to mock.
2. An invalid or rejected API key fails loudly with an error.
3. Only when provider == 'mock' does mock emulation execute, and its report is strictly marked 'MOCK'.
"""

import pytest
from agentworld.config import LLMConfig
from agentworld.agents.real_model_runner import RealModelAgent
from agentworld import run


def test_mock_provider_explicitly_labeled():
    cfg = LLMConfig(provider="mock", model="gpt-4o-mini", api_key="")
    agent = RealModelAgent(cfg, seed=42)
    assert agent.provider_mode == "mock"
    assert "MOCK" in agent.display_model

    obs = {"sim_time": 0, "messages": []}
    step_res = agent.step(obs, [])
    metrics = agent.get_metrics(wall_time_ms=10.0, sim_time_sec=0)
    assert metrics["provider_mode"] == "mock"
    assert "MOCK" in metrics["model"]


def test_real_provider_missing_key_fails_loudly():
    cfg = LLMConfig(provider="openai", model="gpt-4o-mini", base_url="https://api.openai.com/v1", api_key="")
    agent = RealModelAgent(cfg, seed=42)
    assert agent.provider_mode == "real"

    obs = {"sim_time": 0, "messages": []}
    with pytest.raises(RuntimeError, match="Missing API key in environment or .env"):
        agent.step(obs, [])


def test_real_provider_invalid_key_fails_loudly():
    # Attempting to call OpenAI with an invalid key must fail with 401 and not silently fall back to mock
    cfg = LLMConfig(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.openai.com/v1",
        api_key="sk-invalid-fake-test-key-for-audit-verification-00000",
        timeout_seconds=5.0,
    )
    agent = RealModelAgent(cfg, seed=42)
    assert agent.provider_mode == "real"

    obs = {"sim_time": 0, "messages": []}
    with pytest.raises(RuntimeError, match="LLM HTTP Error 401"):
        agent.step(obs, [])
