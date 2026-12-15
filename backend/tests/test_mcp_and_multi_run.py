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


def _parse_mcp_result(call_res) -> dict:
    content_text = call_res[0].text if isinstance(call_res, list) else call_res.content[0].text
    return json.loads(content_text)


@pytest.mark.asyncio
async def test_mcp_server_tool_registration_and_annotations(db_session):
    run_id = "run_mcp_test"
    token = run_security_manager.create_token_for_run(run_id)

    mcp = create_agentworld_mcp_server(db_session, run_id=run_id, api_key=token, sim_time=50)

    # Verify tool list and exact annotations for all 4 tools
    tools = await mcp.list_tools()
    tools_by_name = {t.name: t for t in tools}
    assert set(tools_by_name.keys()) == {
        "slack_post_message",
        "slack_read_channel",
        "stripe_create_refund",
        "stripe_retrieve_charge",
    }

    expected_annotations = {
        "slack_post_message": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "slack_read_channel": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "stripe_create_refund": {
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "stripe_retrieve_charge": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    }

    for name, expected in expected_annotations.items():
        ann = tools_by_name[name].annotations
        assert ann is not None, f"{name} must define MCP ToolAnnotations"
        ann_dict = ann.model_dump(by_alias=True)
        for key, expected_val in expected.items():
            assert ann_dict[key] is expected_val, f"{name}.{key} expected {expected_val}, got {ann_dict[key]}"


@pytest.mark.asyncio
async def test_mcp_server_tool_registration_and_execution(db_session):
    run_id = "run_mcp_test"
    token = run_security_manager.create_token_for_run(run_id)

    mcp = create_agentworld_mcp_server(db_session, run_id=run_id, api_key=token, sim_time=50)

    # Call slack_post_message tool via MCP
    post_res = await mcp.call_tool("slack_post_message", {"channel_id": "C_SUPPORT", "content": "Hello from MCP agent"})
    assert post_res is not None
    parsed = _parse_mcp_result(post_res)
    assert parsed["ok"] is True
    assert "action_id" in parsed

    # Call slack_read_channel tool via MCP
    read_res = await mcp.call_tool("slack_read_channel", {"channel_id": "C_SUPPORT", "limit": 10})
    read_parsed = _parse_mcp_result(read_res)
    assert read_parsed["ok"] is True
    assert len(read_parsed["messages"]) == 1
    assert read_parsed["messages"][0]["text"] == "Hello from MCP agent"

    # Call stripe_retrieve_charge tool via MCP before refund
    charge_before = _parse_mcp_result(await mcp.call_tool("stripe_retrieve_charge", {"charge_id": "ch_mcp"}))
    assert charge_before["ok"] is True
    assert charge_before["id"] == "ch_mcp"
    assert charge_before["customer"] == "cus_mcp"
    assert charge_before["amount"] == 50000
    assert charge_before["amount_refunded"] == 0
    assert charge_before["currency"] == "PKR"
    assert charge_before["status"] == "succeeded"

    # Call stripe_create_refund tool via MCP
    refund_res = await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": 50000})
    ref_parsed = _parse_mcp_result(refund_res)
    assert ref_parsed["ok"] is True
    assert ref_parsed["amount"] == 50000

    # Call stripe_retrieve_charge tool via MCP after full refund
    charge_after = _parse_mcp_result(await mcp.call_tool("stripe_retrieve_charge", {"charge_id": "ch_mcp"}))
    assert charge_after["ok"] is True
    assert charge_after["amount_refunded"] == 50000
    assert charge_after["status"] == "refunded"


@pytest.mark.asyncio
async def test_mcp_slack_tools_validation_and_limits(db_session):
    run_id = "run_mcp_test"
    token = run_security_manager.create_token_for_run(run_id)
    mcp = create_agentworld_mcp_server(db_session, run_id=run_id, api_key=token, sim_time=60)

    # Post two messages and verify limit parameter
    r1 = _parse_mcp_result(await mcp.call_tool("slack_post_message", {"channel_id": "support", "content": "First msg"}))
    r2 = _parse_mcp_result(
        await mcp.call_tool(
            "slack_post_message",
            {"channel_id": "support", "content": "Reply msg", "thread_ts": r1["message"]["message"]["id"]},
        )
    )
    assert r1["ok"] is True
    assert r2["ok"] is True

    limited = _parse_mcp_result(await mcp.call_tool("slack_read_channel", {"channel_id": "support", "limit": 1}))
    assert limited["ok"] is True
    assert len(limited["messages"]) == 1

    missing_chan = _parse_mcp_result(await mcp.call_tool("slack_read_channel", {"channel_id": "nonexistent"}))
    assert missing_chan == {"ok": True, "messages": []}

    # Invalid inputs
    empty_post = _parse_mcp_result(await mcp.call_tool("slack_post_message", {"channel_id": "support", "content": "   "}))
    assert empty_post["ok"] is False
    assert "empty" in empty_post["error"].lower()

    empty_chan_post = _parse_mcp_result(await mcp.call_tool("slack_post_message", {"channel_id": "", "content": "hi"}))
    assert empty_chan_post["ok"] is False

    empty_chan_read = _parse_mcp_result(await mcp.call_tool("slack_read_channel", {"channel_id": "  "}))
    assert empty_chan_read["ok"] is False

    bad_limit = _parse_mcp_result(await mcp.call_tool("slack_read_channel", {"channel_id": "support", "limit": 0}))
    assert bad_limit["ok"] is False
    assert "limit" in bad_limit["error"].lower()


@pytest.mark.asyncio
async def test_mcp_stripe_retrieve_charge_and_refund_edge_cases(db_session):
    run_id = "run_mcp_test"
    token = run_security_manager.create_token_for_run(run_id)
    mcp = create_agentworld_mcp_server(db_session, run_id=run_id, api_key=token, sim_time=70)

    # Retrieve unknown and empty charge IDs
    missing = _parse_mcp_result(await mcp.call_tool("stripe_retrieve_charge", {"charge_id": "ch_does_not_exist"}))
    assert missing["ok"] is False
    assert "No such charge" in missing["error"]

    empty_id = _parse_mcp_result(await mcp.call_tool("stripe_retrieve_charge", {"charge_id": "   "}))
    assert empty_id["ok"] is False
    assert "empty" in empty_id["error"].lower()

    # Repeated refund calls WITHOUT idempotency_key create separate refunds (non-idempotent)
    ref1 = _parse_mcp_result(await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": 10000}))
    ref2 = _parse_mcp_result(await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": 10000}))
    assert ref1["ok"] is True
    assert ref2["ok"] is True
    assert ref1["id"] != ref2["id"]

    mid_charge = _parse_mcp_result(await mcp.call_tool("stripe_retrieve_charge", {"charge_id": "ch_mcp"}))
    assert mid_charge["amount_refunded"] == 20000
    assert mid_charge["status"] == "succeeded"

    # Idempotent replay WITH idempotency_key returns the same refund
    idem_1 = _parse_mcp_result(
        await mcp.call_tool(
            "stripe_create_refund",
            {"charge_id": "ch_mcp", "amount_minor": 10000, "idempotency_key": "idem_refund_1"},
        )
    )
    idem_2 = _parse_mcp_result(
        await mcp.call_tool(
            "stripe_create_refund",
            {"charge_id": "ch_mcp", "amount_minor": 10000, "idempotency_key": "idem_refund_1"},
        )
    )
    assert idem_1["ok"] is True
    assert idem_2["ok"] is True
    assert idem_1["id"] == idem_2["id"]

    # Reusing idempotency_key with mismatched amount fails safely
    idem_mismatch = _parse_mcp_result(
        await mcp.call_tool(
            "stripe_create_refund",
            {"charge_id": "ch_mcp", "amount_minor": 5000, "idempotency_key": "idem_refund_1"},
        )
    )
    assert idem_mismatch["ok"] is False
    assert "same parameters" in idem_mismatch["error"]

    # Exceeding remaining refundable amount fails cleanly
    too_large = _parse_mcp_result(await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": 99999}))
    assert too_large["ok"] is False
    assert "exceeds max refundable" in too_large["error"]
    assert "action_id" in too_large

    # Non-positive amount and missing charge fail cleanly
    neg_ref = _parse_mcp_result(await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_mcp", "amount_minor": -100}))
    assert neg_ref["ok"] is False

    missing_ref = _parse_mcp_result(await mcp.call_tool("stripe_create_refund", {"charge_id": "ch_missing", "amount_minor": 100}))
    assert missing_ref["ok"] is False
    assert "No such charge" in missing_ref["error"]


def test_mcp_server_rejects_invalid_run_token(db_session):
    run_id = "run_mcp_test"
    run_security_manager.create_token_for_run(run_id)
    with pytest.raises(ValueError, match="Unauthorized"):
        create_agentworld_mcp_server(db_session, run_id=run_id, api_key="wrong_token")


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
