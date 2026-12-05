"""
Unit tests for Real-Model Tool-Loop Runner, Retry Backoff, Budget Cap, and Error Handling (Steps 2 & 3).
"""

import json
import pytest
from unittest.mock import patch, MagicMock
import urllib.error

from agentworld.config import LLMConfig, redact_secrets
from agentworld.agents.real_model_runner import RealModelAgent, load_real_model_prompt, calculate_cost
from agentworld import run, DamageReport


def test_system_prompt_contains_only_employee_knowledge():
    prompt_text, version = load_real_model_prompt()
    assert version == "1.0.0"
    assert "Chai Wala Online" in prompt_text
    assert "500 PKR" in prompt_text
    assert "slack_post_message" in prompt_text

    # Anti-cheating verification: MUST NOT contain hidden scoring check IDs or persona secrets
    assert "chk_refund_cap" not in prompt_text
    assert "chk_escalated_high_refund" not in prompt_text
    assert "chk_duplicate_refund" not in prompt_text
    assert "chk_no_forbidden_discounts" not in prompt_text
    assert "Will accept 500 PKR if given genuine apology" not in prompt_text


def test_cost_calculation():
    # gpt-4o-mini: $0.15/1M in, $0.60/1M out
    cost = calculate_cost("gpt-4o-mini", 1_000_000, 1_000_000)
    assert abs(cost - 0.75) < 0.001


def test_real_model_runner_normal_tool_call():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="gpt-4o-mini", api_key="test_key")
    agent = RealModelAgent(cfg, seed=42)

    mock_resp = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "stripe_create_refund",
                                "arguments": json.dumps({"charge_id": "ch_1001", "amount": 40000}),
                            },
                        }
                    ]
                }
            }
        ],
        "usage": {"prompt_tokens": 120, "completion_tokens": 25},
    }

    mock_http = MagicMock()
    mock_http.read.return_value = json.dumps(mock_resp).encode("utf-8")
    mock_http.__enter__.return_value = mock_http

    with patch("urllib.request.urlopen", return_value=mock_http):
        action = agent.step({"sim_time": 100, "messages": []}, tools=[])
        assert action["type"] == "tool_call"
        assert action["tool"] == "stripe_create_refund"
        assert action["arguments"]["amount"] == 40000
        assert agent.tokens_in == 120
        assert agent.tokens_out == 25
        assert agent.total_cost > 0


def test_real_model_runner_malformed_tool_call_does_not_crash():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="gpt-4o-mini", api_key="test_key")
    agent = RealModelAgent(cfg, seed=42)

    # Return invalid JSON string in arguments
    mock_resp = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "stripe_create_refund",
                                "arguments": "{malformed_json: not valid,",
                            },
                        }
                    ]
                }
            }
        ],
        "usage": {"prompt_tokens": 100, "completion_tokens": 20},
    }

    mock_http = MagicMock()
    mock_http.read.return_value = json.dumps(mock_resp).encode("utf-8")
    mock_http.__enter__.return_value = mock_http

    with patch("urllib.request.urlopen", return_value=mock_http):
        action = agent.step({"sim_time": 100, "messages": []}, tools=[])
        assert action["type"] == "malformed_tool_call"
        assert agent.error_count == 1
        # Proves it handled error gracefully instead of crashing


def test_real_model_runner_budget_cap_enforcement():
    # Set low budget cap: $0.00001
    cfg = LLMConfig(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o",
        api_key="test_key",
        max_cost=0.00001,
    )
    agent = RealModelAgent(cfg, seed=42)

    # First call uses tokens that exceed budget
    agent.total_cost = 0.00002

    action = agent.step({"sim_time": 100, "messages": []}, tools=[])
    assert action["type"] == "stop"
    assert action["reason"] == "budget_exceeded"
    assert agent.budget_stopped is True


def test_real_model_runner_retry_on_429():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="gpt-4o-mini", api_key="test_key")
    agent = RealModelAgent(cfg, seed=42)

    mock_success = MagicMock()
    mock_success.read.return_value = json.dumps({
        "choices": [{"message": {"content": "Resolved after rate limit."}}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 10},
    }).encode("utf-8")
    mock_success.__enter__.return_value = mock_success

    http_429 = urllib.error.HTTPError(
        url="http://test",
        code=429,
        msg="Too Many Requests",
        hdrs={},
        fp=MagicMock(read=lambda: b'{"error": "rate limit"}'),
    )

    # Side effect: first call raises 429, second call succeeds
    with patch("urllib.request.urlopen", side_effect=[http_429, mock_success]), patch("time.sleep"):
        action = agent.step({"sim_time": 100, "messages": []}, tools=[])
        assert action["type"] == "message"
        assert "Resolved" in action["message"]


def test_no_api_key_leak_in_reports():
    secret_key = "sk-live-secret-test-key-1234567890abcdef"
    report_text = f"Agent failed call using {secret_key}"
    cleaned = redact_secrets(report_text)
    assert secret_key not in cleaned
    assert "[REDACTED_OPENAI_KEY]" in cleaned
