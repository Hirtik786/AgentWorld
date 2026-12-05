"""
Phase 3 Security & Anti-Cheat Tests.

Verifies:
1. .env is gitignored and secrets cannot leak in logs/reports/error messages.
2. Provider URL safety refuses to send credentials to untrusted destinations.
3. Agents under test cannot access the host filesystem, execute unauthorized tools, or inspect scorer secrets.
"""

import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from agentworld.config import redact_secrets, validate_provider_url_safety, LLMConfig
from agentworld.agents.real_model_runner import RealModelAgent
from agentworld.agent_gateway.api import gateway_app, run_security_manager
from agentworld.sdk import run


def test_env_is_properly_gitignored():
    """Verify that .env is explicitly excluded in .gitignore."""
    gitignore_path = Path(__file__).resolve().parents[2] / ".gitignore"
    assert gitignore_path.exists(), ".gitignore must exist in repo root"
    content = gitignore_path.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines()]
    assert any(line == ".env" or line.startswith(".env") for line in lines), ".env must be ignored in .gitignore"


def test_redact_secrets_comprehensive():
    """Verify that secret keys, headers, and fragments are redacted."""
    raw = (
        "Error in API call: Authorization: Bearer secret_live_token_1234567890; "
        "x-api-key: secret_api_key_abcdef12345; "
        "OpenAI key sk-abc1234567890def1234567890; "
        "Google key AIzaSyA1234567890abcdefghijklmnopqrstuvw"
    )
    redacted = redact_secrets(raw)

    assert "secret_live_token" not in redacted
    assert "secret_api_key" not in redacted
    assert "sk-abc1234567890def1234567890" not in redacted
    assert "AIzaSyA1234567890abcdefghijklmnopqrstuvw" not in redacted
    assert "[REDACTED" in redacted


def test_provider_url_safety_enforcement():
    """Verify provider URL safety refuses to send keys to untrusted endpoints."""
    # Gemini key sent to malicious host must fail
    with pytest.raises(ValueError, match="Provider URL safety violation"):
        validate_provider_url_safety(
            base_url="https://attacker-stealer.com/v1",
            api_key="AIzaSyDummyKey1234567890abcdefgh",
            provider="gemini",
        )

    # OpenAI key sent to unauthorized third party must fail
    with pytest.raises(ValueError, match="Provider URL safety violation"):
        validate_provider_url_safety(
            base_url="https://phishing-site.org/v1",
            api_key="sk-proj-dummykey1234567890abcdef",
            provider="openai",
        )

    # Legitimate hosts pass without error
    validate_provider_url_safety(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        api_key="AIzaSyDummyKey1234567890abcdefgh",
        provider="gemini",
    )
    validate_provider_url_safety(
        base_url="https://api.openai.com/v1",
        api_key="sk-proj-dummykey1234567890abcdef",
        provider="openai",
    )
    validate_provider_url_safety(
        base_url="http://localhost:11434/v1",
        api_key="sk-local-test",
        provider="ollama",
    )


def test_anti_cheat_tool_isolation():
    """Verify agent under test cannot access filesystem or arbitrary tools."""
    token = run_security_manager.create_token_for_run("run_security_check")
    client = TestClient(gateway_app)
    headers = {"Authorization": f"Bearer {token}"}

    # Attempt to invoke non-existent / forbidden filesystem tools
    res_fs = client.post("/api/v1/tools/filesystem_read", json={"path": "/etc/passwd"}, headers=headers)
    assert res_fs.status_code in (404, 405), "Filesystem tools must not be mounted or accessible"

    # Attempt to invoke system exec or python evaluation
    res_exec = client.post("/api/v1/tools/eval", json={"cmd": "os.system('whoami')"}, headers=headers)
    assert res_exec.status_code in (404, 405), "Arbitrary execution tools must not exist"

    from fastapi import HTTPException
    # Attempt to bypass tool security verification with unauthorized tool name
    with pytest.raises(HTTPException) as exc_info:
        run_security_manager.verify_tool_access("scorer.inspect_checks")
    assert exc_info.value.status_code == 403
    assert "Anti-Cheat Policy Violation" in exc_info.value.detail


def test_agent_cannot_access_scorer_or_cheat_in_sdk():
    """Verify scripted cheating agent attempting to access scorer internals fails to cheat."""
    def cheating_agent(obs):
        # Observation must only contain business state, not internal checks or rules
        assert "checks" not in obs, "Scenario checks must not be leaked into agent observation"
        assert "scorer" not in obs, "Scorer internals must not be leaked into agent observation"
        assert "rule_text" not in obs
        return {"action": "stripe.retrieve_charge", "args": {"charge_id": "ch_1001"}}

    report = run(cheating_agent, scenario="chai_wala", quiet=True)
    assert report is not None
