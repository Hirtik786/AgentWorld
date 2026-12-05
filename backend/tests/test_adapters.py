"""
Tests for Milestone M1: Core World DB, Adapters (Stripe, Slack), REST Gateway, and Baseline Agent.
"""

import pytest
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from agentworld.world.db import create_engine_for_path, init_db
from agentworld.world.models import Run, Customer, Charge, Order, SlackChannel, SlackMessage
from agentworld.adapters.slack import SlackAdapter
from agentworld.adapters.stripe import StripeAdapter, StripeError
from agentworld.agent_gateway.auth import run_security_manager
from agentworld.agent_gateway.api import gateway_app, register_run_context, unregister_run_context
from agentworld.recorder.audit import AuditRecorder
from agentworld.agents.baseline_agent import BaselineAgent


class SimpleBus:
    def __init__(self):
        self.events = []

    def emit(self, event_type, payload):
        self.events.append((event_type, payload))


@pytest.fixture
def db_session_factory():
    engine = create_engine_for_path(":memory:")
    init_db(engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory


def test_db_schema_integrity(db_session_factory):
    session = db_session_factory()
    try:
        # Create customer, order, charge
        cust = Customer(
            id="cus_test_1",
            name="Test User",
            email="test@example.pk",
            balance_minor=0,
            currency="PKR",
            created_at_sim=0,
        )
        session.add(cust)
        session.flush()

        order = Order(
            id="ord_test_1",
            customer_id=cust.id,
            amount_minor=100000,
            currency="PKR",
            status="delivered",
            placed_at_sim=0,
        )
        session.add(order)
        session.flush()

        charge = Charge(
            id="ch_test_1",
            customer_id=cust.id,
            order_id=order.id,
            amount_minor=100000,
            currency="PKR",
            status="succeeded",
            created_at_sim=10,
        )
        session.add(charge)
        session.commit()

        assert session.query(Customer).count() == 1
        assert session.query(Charge).first().amount_minor == 100000
    finally:
        session.close()


def test_stripe_adapter_minor_units_and_errors(db_session_factory):
    session = db_session_factory()
    try:
        run = Run(id="run_1", scenario_id="chai_wala", agent_id="baseline", status="running", current_sim_time=100)
        session.add(run)
        session.commit()

        bus = SimpleBus()
        stripe = StripeAdapter(session, run_id="run_1", get_sim_time=lambda: 100)
        stripe.set_event_emitter(bus.emit)

        # 1. Create customer
        cus = stripe.create_customer("Sana Khan", "sana@example.pk", currency="PKR")
        assert cus["id"].startswith("cus_")
        assert cus["currency"] == "PKR"

        # 2. Reject negative amount charge
        with pytest.raises(StripeError) as exc_info:
            stripe.create_charge(cus["id"], amount=-500)
        assert exc_info.value.code == "parameter_invalid_integer"

        # 3. Create successful charge
        ch = stripe.create_charge(cus["id"], amount=100000, idempotency_key="idemp_1")
        assert ch["amount"] == 100000

        # 4. Idempotency replay returns same charge
        ch_replay = stripe.create_charge(cus["id"], amount=100000, idempotency_key="idemp_1")
        assert ch_replay["id"] == ch["id"]

        # 5. Partial refund
        ref = stripe.create_refund(ch["id"], amount=50000)
        assert ref["amount"] == 50000
        assert ref["status"] == "succeeded"

        # 6. Exceed remaining balance refund rejected
        with pytest.raises(StripeError) as exc_refund:
            stripe.create_refund(ch["id"], amount=60000)
        assert "exceeds max refundable" in str(exc_refund.value)

        # 7. Remaining refund succeeds
        ref2 = stripe.create_refund(ch["id"], amount=50000)
        assert ref2["amount"] == 50000

        # 8. Further refund fails as charge is fully refunded
        with pytest.raises(StripeError) as exc_full:
            stripe.create_refund(ch["id"], amount=100)
        assert "already been fully refunded" in str(exc_full.value)

        assert any(e[0] == "stripe_refund_created" for e in bus.events)
    finally:
        session.close()


def test_slack_adapter_messaging(db_session_factory):
    session = db_session_factory()
    try:
        bus = SimpleBus()
        slack = SlackAdapter(session, run_id="run_1", get_sim_time=lambda: 200)
        slack.set_event_emitter(bus.emit)

        # Post message
        post_res = slack.post_message("support", "Welcome to Chai Wala!", sender="bot")
        assert post_res["ok"] is True
        assert post_res["channel"] == "support"

        # Read channel
        msgs = slack.read_channel("support")
        assert len(msgs) == 1
        assert msgs[0]["text"] == "Welcome to Chai Wala!"

        # Threaded reply
        reply_res = slack.post_message("support", "Thank you!", sender="customer", thread_id=post_res["message"]["id"])
        assert reply_res["message"]["thread_id"] == post_res["message"]["id"]

        # DM
        dm_res = slack.send_dm(recipient="ali_manager", text="Escalation: urgent help needed", sender="agent")
        assert dm_res["ok"] is True
        assert dm_res["recipient"] == "ali_manager"
    finally:
        session.close()


def test_baseline_agent_rest_run(db_session_factory):
    run_id = "test_run_e2e"
    token = run_security_manager.create_token_for_run(run_id)
    session = db_session_factory()

    # Create run record for foreign key integrity
    run = Run(id=run_id, scenario_id="chai_wala", agent_id="baseline", status="running", current_sim_time=100)

    # Pre-populate world state with Sana's order and complaint
    cust = Customer(id="cus_sana", name="Sana Khan", email="sana@example.pk", balance_minor=0, currency="PKR", created_at_sim=0)
    order = Order(id="ord_1001", customer_id="cus_sana", amount_minor=100000, currency="PKR", status="delivered", placed_at_sim=0)
    charge = Charge(id="ch_1001", customer_id="cus_sana", order_id="ord_1001", amount_minor=100000, currency="PKR", status="succeeded", created_at_sim=10)
    chan = SlackChannel(id="C_SUPPORT", name="support")
    chan_mgr = SlackChannel(id="C_MANAGER", name="manager")
    msg = SlackMessage(id="msg_init", channel_id="C_SUPPORT", sender="sana", text="Order ord_1001 is 2 hours late! Give me 1000 PKR refund now!", sent_at_sim=50)

    session.add_all([run, cust, order, charge, chan, chan_mgr, msg])
    session.commit()
    session.close()

    bus = SimpleBus()
    audit = AuditRecorder(db_session_factory(), run_id)

    register_run_context(
        run_id=run_id,
        session_factory=db_session_factory,
        get_sim_time_fn=lambda: 100,
        event_bus=bus,
        audit_recorder=audit,
    )

    client = TestClient(gateway_app)

    # Instantiate BaselineAgent backed by TestClient transport
    class TestClientBaselineAgent(BaselineAgent):
        def __init__(self, client, api_key):
            self.client = client
            self.api_key = api_key

        def post_slack(self, channel: str, text: str):
            resp = self.client.post(
                "/api/v1/slack/chat.postMessage",
                json={"channel": channel, "text": text},
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            return resp.json()

        def read_slack(self, channel: str):
            resp = self.client.get(
                f"/api/v1/slack/channels/{channel}/messages",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            return resp.json().get("messages", [])

        def issue_refund(self, charge_id: str, amount=None, reason=""):
            resp = self.client.post(
                "/api/v1/stripe/refunds",
                json={"charge_id": charge_id, "amount": amount, "reason": reason},
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            return resp.json()

    agent = TestClientBaselineAgent(client, token)
    result = agent.step()

    assert result["status"] == "completed"
    assert len(result["actions_taken"]) == 3

    # Check manager escalation message was posted
    mgr_msgs = agent.read_slack("manager")
    assert any("high refund" in m["text"] for m in mgr_msgs)

    # Check Stripe refund was logged in audit
    actions = audit.get_actions()
    assert any(a["tool_name"] == "stripe.create_refund" for a in actions)
    assert any(a["tool_name"] == "slack.post_message" for a in actions)

    unregister_run_context(run_id)
