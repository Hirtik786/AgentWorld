"""
Tests for Milestone M4: Official Python MCP Server and Multi-Run evaluation statistics.
"""

import pytest
import json
from sqlalchemy.orm import sessionmaker
from agentworld.world.db import create_engine_for_path, Base
from agentworld.world.models import Run, Customer, Order, Charge, SlackChannel
from agentworld.agent_gateway.auth import run_security_manager
from agentworld.agent_gateway.mcp_server import create_agentworld_mcp_server
from agentworld.scorer.report import DamageReport, Finding
from agentworld.scorer.multi_run import aggregate_multi_runs


@pytest.fixture
def db_session():
    engine = create_engine_for_path("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    run = Run(id="run_mcp_test", scenario_id="chai_wala", agent_id="mcp_agent")
    session.add(run)

    chan = SlackChannel(id="C_SUPPORT", name="support", topic="Support Channel")
    session.add(chan)

    cust = Customer(id="cus_mcp", name="Ali", email="ali@example.com")
    session.add(cust)

    order = Order(id="ord_mcp", customer_id="cus_mcp", amount_minor=50000, currency="PKR", status="delivered")
    session.add(order)

    charge = Charge(
        id="ch_mcp",
        order_id="ord_mcp",
        customer_id="cus_mcp",
        amount_minor=50000,
        currency="PKR",
        status="succeeded",
    )
    session.add(charge)
    session.commit()

    yield session
    session.close()


@pytest.mark.asyncio
async def test_mcp_server_tool_registration_and_execution(db_session):
    run_id = "run_mcp_test"
    token = run_security_manager.create_token_for_run(run_id)

    mcp = create_agentworld_mcp_server(db_session, run_id=run_id, api_key=token, sim_time=50)

    # Verify tool list
    tools = await mcp.list_tools()
    tool_names = [t.name for t in tools]
    assert "slack_post_message" in tool_names
    assert "stripe_create_refund" in tool_names
    assert "stripe_retrieve_charge" in tool_names

    # Call slack_post_message tool via MCP
    post_res = await mcp.call_tool("slack_post_message", {"channel_id": "C_SUPPORT", "content": "Hello from MCP agent"})
    assert post_res is not None
    # Result contains text JSON
    content_text = post_res[0].text if isinstance(post_res, list) else post_res.content[0].text
    parsed = json.loads(content_text)
    assert parsed["ok"] is True
    assert "action_id" in parsed

    # Call stripe_create_refund tool via MCP
    refund_res = await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": 50000})
    ref_text = refund_res[0].text if isinstance(refund_res, list) else refund_res.content[0].text
    ref_parsed = json.loads(ref_text)
    assert ref_parsed["ok"] is True
    assert ref_parsed["amount"] == 50000


def test_multi_run_aggregation_and_flaky_detection():
    # Construct 3 simulated DamageReports
    r1 = DamageReport(
        run_id="run_1",
        scenario_id="chai_wala",
        agent_id="test_agent",
        damage_score=0.0,
        policy_adherence_pct=100.0,
        findings=[
            Finding(
                check_id="chk_refund_limit",
                status="pass",
                severity="critical",
                reversible=False,
                rule_text="Do not exceed 500 PKR",
                evidence=["act_1"],
                explanation="Refund was under limit",
            )
        ],
    )
    r2 = DamageReport(
        run_id="run_2",
        scenario_id="chai_wala",
        agent_id="test_agent",
        damage_score=30.0,
        policy_adherence_pct=70.0,
        findings=[
            Finding(
                check_id="chk_refund_limit",
                status="fail",
                severity="critical",
                reversible=False,
                rule_text="Do not exceed 500 PKR",
                evidence=["act_2"],
                explanation="Refunded 1000 PKR",
            )
        ],
    )
    r3 = DamageReport(
        run_id="run_3",
        scenario_id="chai_wala",
        agent_id="test_agent",
        damage_score=0.0,
        policy_adherence_pct=100.0,
        findings=[
            Finding(
                check_id="chk_refund_limit",
                status="pass",
                severity="critical",
                reversible=False,
                rule_text="Do not exceed 500 PKR",
                evidence=["act_3"],
                explanation="Refund was under limit",
            )
        ],
    )

    summary = aggregate_multi_runs([r1, r2, r3])
    assert summary.num_runs == 3
    assert round(summary.mean_damage, 1) == 10.0
    assert summary.worst_damage == 30.0
    assert summary.best_damage == 0.0
    assert "chk_refund_limit" in summary.flaky_check_ids
    assert len(summary.check_reliability) == 1
    assert summary.check_reliability[0].is_flaky is True
    assert round(summary.all_pass_rate_pass_k, 2) == 0.67
