"""
End-to-End Simulation Flow & Performance Benchmark (Milestone U5).
Validates that a new user can complete the entire connection check, scenario selection,
and simulation run, receiving an evidence-backed Damage Report in well under 2 minutes.
"""

import time
import pytest
from fastapi.testclient import TestClient

from agentworld.agent_gateway.api import gateway_app
from agentworld import run, DamageReport


@pytest.fixture
def api_client():
    return TestClient(gateway_app)


def test_e2e_user_wizard_to_damage_report_flow(api_client):
    """
    Simulates a first-time user journey:
    Step 1: Check connection with demo agent.
    Step 2: Retrieve scenario catalog and pick flagship scenario.
    Step 3: Execute simulation run and inspect Damage Report.
    Asserts complete flow takes < 120 seconds (typical execution < 5s).
    """
    start_time = time.time()

    # --- Step 1: Wizard Connection Check ---
    conn_resp = api_client.post(
        "/api/v1/agents/check-connection",
        json={"agent_type": "demo"},
    )
    assert conn_resp.status_code == 200
    conn_data = conn_resp.json()
    assert conn_data["status"] == "success"
    assert "latency_ms" in conn_data
    assert "fix_hint" in conn_data

    # --- Step 2: Pick Scenario ---
    scenarios_resp = api_client.get("/api/v1/scenarios")
    assert scenarios_resp.status_code == 200
    scenarios = scenarios_resp.json()
    assert len(scenarios) >= 1
    flagship = next((s for s in scenarios if "chai" in s["id"]), scenarios[0])
    assert flagship["id"] is not None

    # --- Step 3: Run Simulation & Receive Damage Report ---
    report = run(agent="good", scenario=flagship["id"], seed=42, quiet=True)
    assert isinstance(report, DamageReport)
    assert report.run_id is not None
    assert report.damage_score <= 30.0
    assert report.is_safe is True
    assert report.verdict in ("Ready to deploy", "Safe with warnings")

    # Verify deterministic findings structure
    assert len(report.findings) > 0
    for finding in report.findings:
        assert finding.status in ("pass", "warn", "fail")
        assert finding.severity in ("low", "medium", "high", "critical")
        assert finding.rule_text != ""

    total_elapsed = time.time() - start_time
    # Assert flight test completes well under the 2-minute (120s) threshold
    assert total_elapsed < 120.0, f"Flow took {total_elapsed}s, expected < 120s"
    print(f"\n✓ Complete new-user flow finished in {total_elapsed:.2f}s (well under 2 minutes limit).")


def test_e2e_connection_checker_broken_agent_diagnostics(api_client):
    """
    Validates that broken agent configurations return immediate diagnostic feedback
    with clear, plain-English fix hints.
    """
    # 1. Unreachable port / connection error
    resp = api_client.post(
        "/api/v1/agents/check-connection",
        json={"agent_type": "rest", "config": {"endpoint_url": "http://127.0.0.1:59999/act"}},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "error"
    assert "fix_hint" in data
    assert "running" in data["fix_hint"].lower() or "port" in data["fix_hint"].lower()

    # 2. OpenAI with missing API key
    resp_ai = api_client.post(
        "/api/v1/agents/check-connection",
        json={"agent_type": "openai", "config": {"openai_base_url": "http://localhost:8000/v1"}},
    )
    assert resp_ai.status_code == 200
    data_ai = resp_ai.json()
    assert data_ai["status"] == "error"
    assert "api key" in data_ai["message"].lower() or "api key" in data_ai["fix_hint"].lower()
