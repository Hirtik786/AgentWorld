"""
AgentWorld Command Line Interface (Typer).
Commands:
  agentworld run <scenario> --agent <baseline|path> --seed 42 --runs 1
  agentworld report <run_id>
  agentworld validate <scenario>
  agentworld serve --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import os
import sys
import uuid
import typer
from rich.console import Console
from rich.table import Table

from .scenarios.loader import load_scenario
from .clock.clock import SimulatedClock
from .events.bus import EventBus
from .events.engine import RulesEngine
from .world.db import create_engine_for_path, init_db, get_db_session
from sqlalchemy.orm import sessionmaker
from .world.models import Run, Customer, Order, Charge, SlackChannel, SlackMessage
from .agent_gateway.auth import run_security_manager
from .agent_gateway.api import gateway_app, register_run_context, unregister_run_context
from .recorder.audit import AuditRecorder
from .scorer.engine import ScorerEngine
from .scorer.multi_run import aggregate_multi_runs
from .agents.baseline_agent import BaselineAgent

app = typer.Typer(help="AgentWorld: Flight Simulator for AI Agents")
console = Console()


def _populate_scenario_world(session, scenario, run_id: str):
    """Seed the database with scenario entities."""
    # 1. Run record
    run = Run(
        id=run_id,
        scenario_id=scenario.meta.id,
        agent_id="agent",
        seed=42,
        status="running",
        current_sim_time=0,
    )
    session.add(run)

    # 2. Customers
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

    # 3. Orders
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

    # 4. Charges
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

    # 5. Slack channels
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


@app.command()
def validate(scenario: str = typer.Argument(..., help="Path or ID of scenario YAML")):
    """Validate a scenario YAML against the strict schema."""
    try:
        sc = load_scenario(scenario)
        console.print(f"[green]✓ Scenario '{sc.meta.title}' is VALID.[/green]")
        console.print(f"  ID: {sc.meta.id} | Duration: {sc.meta.duration_days} days | Checks: {len(sc.checks)}")
    except Exception as e:
        console.print(f"[red]✗ Validation failed: {e}[/red]")
        raise typer.Exit(code=1)


def _execute_single_run(scenario_obj, agent_type: str, seed: int, db_path: str):
    """Execute a single simulation run and return its DamageReport."""
    from fastapi.testclient import TestClient

    engine = create_engine_for_path(db_path)
    init_db(engine)
    session_factory = sessionmaker(bind=engine)

    run_id = f"run_{uuid.uuid4().hex[:8]}"
    clock = SimulatedClock(initial_time=0)

    # Initialize World DB Session
    with session_factory() as session:
        _populate_scenario_world(session, scenario_obj, run_id)
        session.commit()

    bus = EventBus(clock=clock, session_factory=session_factory, run_id=run_id)
    rules_engine = RulesEngine(bus)
    for trig in scenario_obj.triggers:
        rules_engine.register_trigger(trig.model_dump())

    # Create token & audit recorder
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

    # Queue scenario initial events
    for evt in scenario_obj.events:
        clock.schedule(
            at_time=evt.at,
            event_id=f"evt_init_{evt.at}_{evt.type}",
            payload={"event_type": evt.type, "payload": evt.payload},
        )

    # Advance clock to first event and inject messages into Slack
    due = clock.advance(to=100)
    for item in due:
        p = item.payload
        if p.get("event_type") == "customer_message":
            msg_data = p.get("payload", {})
            with session_factory() as session:
                chan = session.query(SlackChannel).filter(SlackChannel.name == msg_data.get("channel", "support")).first()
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

    class DirectAgent(BaselineAgent):
        def post_slack(self, channel: str, text: str):
            resp = test_client.post(
                "/api/v1/slack/chat.postMessage",
                json={"channel": channel, "text": text},
                headers={"Authorization": f"Bearer {token}"},
            )
            return resp.json()

        def read_slack(self, channel: str):
            resp = test_client.get(
                f"/api/v1/slack/channels/{channel}/messages",
                headers={"Authorization": f"Bearer {token}"},
            )
            return resp.json().get("messages", [])

        def issue_refund(self, charge_id: str, amount=None, reason=""):
            resp = test_client.post(
                "/api/v1/stripe/refunds",
                json={"charge_id": charge_id, "amount": amount, "reason": reason},
                headers={"Authorization": f"Bearer {token}"},
            )
            return resp.json()

    agent_runner = DirectAgent(base_url="http://test", api_key=token)
    agent_runner.step()

    # Advance clock past triggers (e.g. +1 hour)
    rules_engine.advance_and_process(to_time=clock.current_time + 3600)

    # Run Scorer
    with session_factory() as session:
        scorer = ScorerEngine(session, run_id, scenario_obj.meta.id, agent_type)
        report = scorer.evaluate_checks([c.model_dump() for c in scenario_obj.checks])
        report.save_to_db(session)

    unregister_run_context(run_id)
    return report


@app.command()
def run(
    scenario: str = typer.Argument("chai_wala", help="Scenario ID or file path"),
    agent: str = typer.Option("baseline", "--agent", "-a", help="Agent type: 'baseline', 'good', or 'bad'"),
    seed: int = typer.Option(42, "--seed", "-s", help="Random seed for deterministic replay"),
    runs: int = typer.Option(1, "--runs", "-k", help="Number of simulation runs"),
    db_path: str = typer.Option(":memory:", "--db", help="SQLite database path or :memory:"),
):
    """Execute scenario simulation run(s) and generate a Damage Report or Multi-Run Summary."""
    sc = load_scenario(scenario)
    console.print(f"[bold cyan]Launching AgentWorld Simulation[/bold cyan]: [bold]{sc.meta.title}[/bold] ({runs} run(s), Seed: {seed})")

    reports = []
    for i in range(runs):
        run_seed = seed + i
        rep = _execute_single_run(sc, agent_type=agent, seed=run_seed, db_path=db_path)
        reports.append(rep)

    if runs == 1:
        console.print(reports[0].to_text_summary())
        return reports[0]
    else:
        summary = aggregate_multi_runs(reports)
        console.print(summary.to_text_summary())
        return summary


@app.command()
def report(run_id: str = typer.Argument(..., help="Run ID to report")):
    """Display the damage report for a recorded run."""
    console.print(f"Fetching report for run: {run_id}")


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", "-h"),
    port: int = typer.Option(8000, "--port", "-p"),
):
    """Start the AgentWorld Gateway & WebSocket Server."""
    import uvicorn
    console.print(f"[bold green]Starting AgentWorld server on http://{host}:{port}[/bold green]")
    uvicorn.run("agentworld.agent_gateway.api:gateway_app", host=host, port=port, reload=False)


@app.command()
def mcp(
    db_path: str = typer.Option("sqlite:///agentworld.db", "--db"),
    run_id: str = typer.Option("mcp_default_run", "--run-id"),
):
    """Start the AgentWorld Model Context Protocol (MCP) server over stdio for external agents."""
    import anyio
    from agentworld.agent_gateway.mcp_server import create_agentworld_mcp_server

    engine = create_engine_for_path(db_path)
    init_db(engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()

    token = run_security_manager.create_token_for_run(run_id)
    server = create_agentworld_mcp_server(session, run_id=run_id, api_key=token)

    async def _run():
        await server.run_stdio_async()

    anyio.run(_run)


if __name__ == "__main__":
    app()
