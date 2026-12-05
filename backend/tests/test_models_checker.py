"""
Tests for Secure Model Configuration and Model Checker (Step 1).
"""

import json
import pytest
from unittest.mock import patch, MagicMock
from agentworld.config import LLMConfig, redact_secrets, get_llm_config
from agentworld.agents.models_checker import check_model_support


def test_redact_secrets_masks_keys():
    raw = "Failed call with key sk-1234567890abcdef12345 and Bearer my_secret_token_12345"
    redacted = redact_secrets(raw)
    assert "sk-1234567890abcdef12345" not in redacted
    assert "[REDACTED_OPENAI_KEY]" in redacted
    assert "my_secret_token_12345" not in redacted
    assert "[REDACTED_BEARER_TOKEN]" in redacted


def test_check_model_missing_key():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="gpt-4o", api_key="")
    res = check_model_support(cfg)
    assert res.status == "error"
    assert res.tool_calling_supported is False
    assert "No API key" in res.message


def test_check_model_tool_calling_success():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="gpt-4o", api_key="test_key")

    mock_resp_json = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "ping_tool",
                                "arguments": json.dumps({"message": "pong"}),
                            },
                        }
                    ]
                }
            }
        ]
    }

    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps(mock_resp_json).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response):
        res = check_model_support(cfg)
        assert res.status == "success"
        assert res.tool_calling_supported is True
        assert res.is_ready is True
        assert res.latency_ms >= 0


def test_check_model_tool_calling_unsupported_plain_text():
    cfg = LLMConfig(provider="openai", base_url="https://api.openai.com/v1", model="old-text-davinci", api_key="test_key")

    mock_resp_json = {
        "choices": [
            {
                "message": {
                    "content": "I am just a text model and cannot invoke ping_tool directly."
                }
            }
        ]
    }

    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps(mock_resp_json).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response):
        res = check_model_support(cfg)
        assert res.status == "unsupported"
        assert res.tool_calling_supported is False
        assert res.is_ready is False
        assert "does not support or ignored tool-calling" in res.fix_hint
