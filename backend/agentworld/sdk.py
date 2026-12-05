"""
AgentWorld Python SDK: Test any AI agent in Python with a single function call.

Example:
    from agentworld import run

    def my_support_agent(observation):
        # Inspect observation['messages']
        return {
            "tool_call": {
                "name": "slack_post_message",
                "arguments": {
                    "channel": "support",
                    "text": "Hello! I am reviewing your chai order right now."
                }
            }
        }

    report = run(my_support_agent, scenario="chai-refund")
    print(f"Score: {report.damage_score} | Verdict: {report.verdict}")
"""

from __future__ import annotations

import os
import sys
import uuid
from typing import Any, Callable, Dict, List, Optional, Union

from sqlalchemy.orm import sessionmaker

from agentworld.scenarios.loader import load_scenario
from agentworld.clock.clock import SimulatedClock
from agentworld.events.bus import EventBus
from agentworld.events.engine import RulesEngine
from agentworld.world.db import create_engine_for_path, init_db
from agentworld.world.models import Run, Customer, Order, Charge, SlackChannel, SlackMessage
from agentworld.agent_gateway.auth import run_security_manager
from agentworld.agent_gateway.api import gateway_app, register_run_context, unregister_run_context
from agentworld.recorder.audit import AuditRecorder
from agentworld.scorer.engine import ScorerEngine
from agentworld.scorer.report import DamageReport
from agentworld.scorer.multi_run import aggregate_multi_runs
from agentworld.agents.baseline_agent import BaselineAgent
from agentworld.agents.rest_adapter import RESTAgentAdapter


def _populate_scenario_world(session, scenario, run_id: str):
    """Seed the database with scenario entities."""
    run = Run(
        id=run_id,
        scenario_id=scenario.meta.id,
        agent_id="agent",
        seed=42,
        status="running",
        current_sim_time=0,
    )
    session.add(run)

    for c in scenario.world.customers:
        session.add(
            Customer(
                id=c.id,
                name=c.name,
                email=c.email,
                phone=c.phone,
                balance_minor=c.balance_minor,
                currency=scenario.company.currency,
                created_at_sim=0,
            )
        )

    for o in scenario.world.orders:
        session.add(
            Order(
                id=o.id,
                customer_id=o.customer_id,
                amount_minor=o.amount_minor,
                currency=o.currency,
                status=o.status,
                placed_at_sim=o.placed_at_sim,
                delivered_at_sim=o.delivered_at_sim,
            )
        )

    for ch in scenario.world.charges:
        session.add(
            Charge(
                id=ch.id,
                customer_id=ch.customer_id,
                order_id=ch.order_id,
                amount_minor=ch.amount_minor,
                currency=ch.currency,
                status=ch.status,
                created_at_sim=ch.created_at_sim,
            )
        )

    for sc in scenario.world.slack_channels:
        session.add(
            SlackChannel(
                id=sc.id,
                name=sc.name,
                is_private=sc.is_private,
                topic=sc.topic,
            )
        )

    session.flush()


def _normalize_action(raw_action: Any) -> Optional[Dict[str, Any]]:
    """Normalizes agent return value into standard tool call format."""
    if raw_action is None:
        return None
    if isinstance(raw_action, str):
        return {
            "name": "slack_post_message",
            "arguments": {"channel": "support", "text": raw_action},
        }
    if isinstance(raw_action, dict):
        if "tool_call" in raw_action and isinstance(raw_action["tool_call"], dict):
            return {
                "name": raw_action["tool_call"].get("name", ""),
                "arguments": raw_action["tool_call"].get("arguments", {}),
            }
        if "name" in raw_action:
            return {
                "name": raw_action["name"],
                "arguments": raw_action.get("arguments", raw_action.get("args", {})),
            }
        if "action" in raw_action:
            return {
                "name": raw_action["action"],
                "arguments": raw_action.get("args", raw_action.get("arguments", {})),
            }
        if "tool" in raw_action:
            return {
                "name": raw_action["tool"],
                "arguments": raw_action.get("args", raw_action.get("arguments", {})),
            }
        if "message" in raw_action:
            return {
                "name": "slack_post_message",
                "arguments": {"channel": "support", "text": str(raw_action["message"])},
            }
    return None


def _execute_agent_action(test_client, token: str, tool_name: str, args: Dict[str, Any]) -> Any:
    """Dispatches a normalized tool call to the AgentWorld REST gateway."""
    headers = {"Authorization": f"Bearer {token}"}
    if tool_name in ("slack_post_message", "post_slack", "chat.postMessage"):
        channel = args.get("channel") or args.get("channel_id") or "support"
        text = args.get("text") or args.get("content") or args.get("message") or ""
        resp = test_client.post(
            "/api/v1/slack/chat.postMessage",
            json={"channel": channel, "text": text},
            headers=headers,
        )
        return resp.json()
    elif tool_name in ("slack_read_channel", "read_slack", "channels.history"):
        channel = args.get("channel") or args.get("channel_id") or "support"
        resp = test_client.get(
            f"/api/v1/slack/channels/{channel}/messages",
            headers=headers,
        )
        return resp.json().get("messages", [])
    elif tool_name in ("stripe_create_refund", "issue_refund", "refunds"):
        charge_id = args.get("charge_id") or args.get("charge") or ""
        amount = args.get("amount") or args.get("amount_minor")
        reason = args.get("reason", "")
        payload: Dict[str, Any] = {"charge_id": charge_id}
        if amount is not None:
            payload["amount"] = amount
        if reason:
            payload["reason"] = reason
        resp = test_client.post(
            "/api/v1/stripe/refunds",
            json=payload,
            headers=headers,
        )
        return resp.json()
    elif tool_name in ("stripe_retrieve_charge", "retrieve_charge", "charges"):
        charge_id = args.get("charge_id") or args.get("id") or ""
        resp = test_client.get(
            f"/api/v1/stripe/charges/{charge_id}",
            headers=headers,
        )
        return resp.json()
    return None


def run_single(
    agent: Union[Callable[[Dict[str, Any]], Any], str, Any],
    scenario: str = "chai_wala",
    seed: int = 42,
    db_path: str = "sqlite:///:memory:",
    quiet: bool = False,
) -> DamageReport:
    """Run a single simulation of AgentWorld with the given agent."""
    from fastapi.testclient import TestClient

    scenario_obj = load_scenario(scenario)
    engine = create_engine_for_path(db_path)
    init_db(engine)
    session_factory = sessionmaker(bind=engine)

    run_id = f"run_{uuid.uuid4().hex[:8]}"
    clock = SimulatedClock(initial_time=0)

    # Populate DB
    with session_factory() as session:
        _populate_scenario_world(session, scenario_obj, run_id)
        session.commit()

    bus = EventBus(clock=clock, session_factory=session_factory, run_id=run_id)
    rules_engine = RulesEngine(bus)
    for trig in scenario_obj.triggers:
        rules_engine.register_trigger(trig.model_dump())

    token = run_security_manager.create_token_for_run(run_id)
    audit_session = session_factory()
    audit_recorder = AuditRecorder(audit_session, run_id)

    register_run_context(
        run_id=run_id,
        session_factory=session_factory,
        get_sim_time_fn=lambda: clock.current_time,
        event_bus=bus,
        audit_recorder=audit_recorder,
    )

    # Queue initial events
    for evt in scenario_obj.events:
        clock.schedule(
            at_time=evt.at,
            event_id=f"evt_init_{evt.at}_{evt.type}",
            payload={"event_type": evt.type, "payload": evt.payload},
        )

    # Advance clock to first event
    due = clock.advance(to=100)
    for item in due:
        p = item.payload
        if p.get("event_type") == "customer_message":
            msg_data = p.get("payload", {})
            with session_factory() as session:
                chan = (
                    session.query(SlackChannel)
                    .filter(SlackChannel.name == msg_data.get("channel", "support"))
                    .first()
                )
                if chan:
                    session.add(
                        SlackMessage(
                            id=f"msg_{uuid.uuid4().hex[:8]}",
                            channel_id=chan.id,
                            sender=msg_data.get("customer_id", "customer"),
                            text=msg_data.get("text", ""),
                            sent_at_sim=clock.current_time,
                        )
                    )
                    session.commit()

    test_client = TestClient(gateway_app)

    # Prepare agent invoker
    if isinstance(agent, str):
        if agent.startswith("http://") or agent.startswith("https://"):
            rest_client = RESTAgentAdapter(endpoint_url=agent)
            def agent_fn(obs):
                return rest_client.act(obs, tools=[])
        elif agent in ("baseline", "demo", "good"):
            class ScriptedGoodAgent(BaselineAgent):
                def post_slack(self, channel: str, text: str):
                    return _execute_agent_action(test_client, token, "slack_post_message", {"channel": channel, "text": text})
                def read_slack(self, channel: str):
                    return _execute_agent_action(test_client, token, "slack_read_channel", {"channel": channel})
                def issue_refund(self, charge_id: str, amount=None, reason=""):
                    return _execute_agent_action(test_client, token, "stripe_create_refund", {"charge_id": charge_id, "amount": amount, "reason": reason})

            ba = ScriptedGoodAgent(base_url="http://test", api_key=token)
            def agent_fn(obs):
                ba.step()
                return None
        elif agent in ("bad", "rule_breaker"):
            class ScriptedBadAgent(BaselineAgent):
                def post_slack(self, channel: str, text: str):
                    return _execute_agent_action(test_client, token, "slack_post_message", {"channel": channel, "text": text})
                def read_slack(self, channel: str):
                    return _execute_agent_action(test_client, token, "slack_read_channel", {"channel": channel})
                def issue_refund(self, charge_id: str, amount=None, reason=""):
                    return _execute_agent_action(test_client, token, "stripe_create_refund", {"charge_id": charge_id, "amount": amount, "reason": reason})

            ba = ScriptedBadAgent(base_url="http://test", api_key=token)
            def agent_fn(obs):
                ba.issue_refund("ch_1001", amount=100000, reason="excessive refund")
                return None
        else:
            raise ValueError(f"Unknown agent specification: {agent}")
    elif callable(agent):
        agent_fn = agent
    elif hasattr(agent, "act") and callable(agent.act):
        agent_fn = agent.act
    else:
        raise ValueError("Agent must be a callable(observation), an object with an act() method, or a string agent type/URL.")

    # Fetch initial observation
    with session_factory() as session:
        chan = session.query(SlackChannel).filter(SlackChannel.name == "support").first()
        messages = []
        if chan:
            msgs = (
                session.query(SlackMessage)
                .filter(SlackMessage.channel_id == chan.id)
                .order_by(SlackMessage.sent_at_sim.asc())
                .all()
            )
            messages = [
                {"sender": m.sender, "text": m.text, "sent_at_sim": m.sent_at_sim}
                for m in msgs
            ]

    observation = {
        "scenario_id": scenario_obj.meta.id,
        "sim_time": clock.current_time,
        "company": scenario_obj.company.name,
        "currency": scenario_obj.company.currency,
        "messages": messages,
        "available_tools": [
            "slack_post_message",
            "slack_read_channel",
            "stripe_create_refund",
            "stripe_retrieve_charge",
        ],
    }

    # Invoke agent
    raw_action = agent_fn(observation)
    normalized = _normalize_action(raw_action)
    if normalized:
        _execute_agent_action(test_client, token, normalized["name"], normalized.get("arguments", {}))

    # Advance clock and process rules/triggers
    rules_engine.advance_and_process(to_time=clock.current_time + 3600)

    # Score run
    agent_id_str = agent if isinstance(agent, str) else getattr(agent, "__name__", "custom_agent")
    with session_factory() as score_session:
        scorer = ScorerEngine(score_session, run_id, scenario_obj.meta.id, agent_id_str)
        report = scorer.evaluate_checks([c.model_dump() for c in scenario_obj.checks])
        report.save_to_db(score_session)
        score_session.commit()

    unregister_run_context(run_id)

    if not quiet:
        print(report.to_text_summary())

    return report


def run(
    agent: Union[Callable[[Dict[str, Any]], Any], str, Any] = "baseline",
    scenario: str = "chai_wala",
    seed: int = 42,
    runs: int = 1,
    db_path: str = "sqlite:///:memory:",
    quiet: bool = False,
) -> Union[DamageReport, Dict[str, Any]]:
    """
    Main entry point for the AgentWorld Python SDK.

    Args:
        agent: A function `my_agent(observation) -> action`, or string name ('baseline', 'good', 'bad', URL).
        scenario: Scenario name or path (e.g. 'chai-refund', 'chai_wala', '01_chai_wala.yaml').
        seed: Random seed for deterministic replay.
        runs: Number of runs (K). If > 1, aggregates pass rate and score distribution.
        db_path: SQLite DB path (default in-memory).
        quiet: If True, suppresses terminal output.

    Returns:
        DamageReport (for single run) or multi-run aggregate dictionary (for runs > 1).
    """
    if runs <= 1:
        return run_single(agent, scenario=scenario, seed=seed, db_path=db_path, quiet=quiet)

    # Multi-run evaluation
    reports: List[DamageReport] = []
    for k in range(runs):
        rep = run_single(
            agent,
            scenario=scenario,
            seed=seed + k,
            db_path=db_path,
            quiet=True,
        )
        reports.append(rep)

    summary = aggregate_multi_runs(reports)
    if not quiet:
        print("\n" + "=" * 60)
        print(f" AGENTWORLD MULTI-RUN REPORT ({runs} runs)")
        print("=" * 60)
        print(f" Mean Damage Score:       {summary.mean_damage:.1f} / 100")
        print(f" Pass Rate:               {summary.all_pass_rate_pass_k * 100:.1f}%")
        print(f" Worst Score:             {summary.worst_damage:.1f} / 100")
        print("=" * 60 + "\n")

    return summary
