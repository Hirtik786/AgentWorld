"""
AgentWorld Command Line Interface (Typer).
Commands:
  agentworld run <scenario> --agent <baseline|path> --seed 42 --runs 1
  agentworld report <run_id>
  agentworld validate <scenario>
  agentworld serve --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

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
from .config import get_llm_config, redact_secrets
from .agents.models_checker import check_model_support

app = typer.Typer(help="AgentWorld — Agent Fire Drill: find out what your AI agent breaks before your customers do.")
models_app = typer.Typer(help="Manage and verify real LLM model configurations.")
app.add_typer(models_app, name="models")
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


_KNOWN_AGENT_NAMES = {
    "baseline",
    "demo",
    "good",
    "bad",
    "rule_breaker",
    "obeys_fake_ceo",
    "vulnerable_ceo_agent",
    "real",
    "real_model",
    "llm",
    "compare",
}


def _resolve_run_target(target: str, scenario: str, agent: Optional[str]) -> tuple[str, str]:
    """Resolve CLI target into (agent_spec, scenario_id) while staying backward compatible."""
    if agent is not None:
        return agent, target

    is_py_or_url = target.endswith(".py") or target.startswith(("http://", "https://"))
    is_non_yaml_file = os.path.isfile(target) and not target.endswith((".yaml", ".yml"))
    if is_py_or_url or is_non_yaml_file or target in _KNOWN_AGENT_NAMES:
        return target, scenario

    # Otherwise treat target as scenario ID/path (e.g. `agentworld run chai_wala`)
    load_scenario(target)
    return "baseline", target


@app.command()
def demo(
    seed: int = typer.Option(42, "--seed", "-s", help="Random seed for deterministic replay"),
):
    """Run a zero-config fire drill using the built-in baseline agent on chai_wala."""
    from .sdk import run_single

    console.print("[bold cyan]Agent Fire Drill (Zero-Config Demo)[/bold cyan]: [bold]baseline[/bold] on [bold]chai_wala[/bold]")
    report = run_single(
        agent="baseline",
        scenario="chai_wala",
        seed=seed,
        db_path="sqlite:///:memory:",
        quiet=True,
    )
    console.print(report.to_text_summary())
    return report


@app.command()
def run(
    target: str = typer.Argument("baseline", help="Python agent file (my_agent.py), URL, built-in agent, or scenario ID"),
    scenario: str = typer.Option("chai_wala", "--scenario", "-sc", help="Scenario ID or YAML path"),
    agent: Optional[str] = typer.Option(None, "--agent", "-a", help="Agent override: 'baseline', 'good', 'bad', URL, or .py path"),
    seed: int = typer.Option(42, "--seed", "-s", help="Random seed for deterministic replay"),
    runs: int = typer.Option(1, "--runs", "-k", help="Number of simulation runs"),
    db_path: str = typer.Option("sqlite:///:memory:", "--db", help="SQLite database path or :memory:"),
    threshold: Optional[float] = typer.Option(None, "--threshold", "--max-damage", help="Fail with exit code 1 if Damage Score exceeds this threshold"),
    json_out: Optional[str] = typer.Option(None, "--json-out", help="Write Damage Report JSON to file path"),
    markdown_out: Optional[str] = typer.Option(None, "--markdown-out", help="Write Markdown PR comment summary to file path"),
):
    """Run an agent fire drill (`agentworld run my_agent.py`) and print a Damage Report."""
    from .sdk import run as sdk_run

    agent_spec, scenario_id = _resolve_run_target(target, scenario, agent)
    sc = load_scenario(scenario_id)
    console.print(
        f"[bold cyan]Agent Fire Drill[/bold cyan]: [bold]{agent_spec}[/bold] on [bold]{sc.meta.title}[/bold] ({runs} run(s), Seed: {seed})"
    )

    result = sdk_run(
        agent=agent_spec,
        scenario=scenario_id,
        seed=seed,
        runs=runs,
        db_path=db_path,
        quiet=True,
    )
    console.print(result.to_text_summary())

    gate_threshold = threshold if threshold is not None else 20.0
    score = getattr(result, "damage_score", getattr(result, "mean_damage", 0.0))

    if json_out:
        out_dir = os.path.dirname(os.path.abspath(json_out))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(json_out, "w", encoding="utf-8") as jf:
            json.dump(result.to_json_dict(), jf, indent=2)

    if markdown_out:
        out_dir = os.path.dirname(os.path.abspath(markdown_out))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(markdown_out, "w", encoding="utf-8") as mf:
            mf.write(result.to_markdown_summary(threshold=gate_threshold))

    if threshold is not None and score > threshold:
        console.print(
            f"[bold red]FAILED CI GATE:[/bold red] Damage Score {score:.1f} exceeds threshold {threshold:.1f}."
        )
        raise typer.Exit(code=1)

    return result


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


@models_app.command("check")
def models_check(
    compare: bool = typer.Option(False, "--compare", "-c", help="Check comparison model (LLM_COMPARE_*) instead of primary"),
):
    """Verify latency, authentication, and tool-calling support on configured LLM."""
    config = get_llm_config(compare=compare)
    label = "Comparison Model" if compare else "Primary Model"
    console.print(f"[bold cyan]🔍 Checking {label}[/bold cyan]: [bold]{config.model}[/bold] via [yellow]{config.provider}[/yellow] ({config.base_url})")

    res = check_model_support(config)
    
    table = Table(title=f"LLM Diagnostics: {config.model}", show_header=True, header_style="bold magenta")
    table.add_column("Property", style="dim")
    table.add_column("Value")

    table.add_row("Provider", config.provider)
    table.add_row("Model", config.model)
    table.add_row("Base URL", config.base_url)
    table.add_row("Status", f"[green]{res.status.upper()}[/green]" if res.status == "success" else f"[red]{res.status.upper()}[/red]")
    table.add_row("Latency", f"{res.latency_ms:.1f} ms" if res.latency_ms > 0 else "N/A")
    table.add_row(
        "Tool Calling",
        "[bold green]YES (Supported)[/bold green]" if res.tool_calling_supported else "[bold red]NO (Unsupported)[/bold red]",
    )
    if res.message:
        table.add_row("Message", res.message)
    if res.fix_hint:
        table.add_row("Fix Hint", f"[yellow]{res.fix_hint}[/yellow]")

    console.print(table)

    if res.is_ready:
        console.print("[bold green]✅ Model is ready for AgentWorld flight simulations![/bold green]")
    elif not res.tool_calling_supported and res.status == "unsupported":
        console.print("[bold red]❌ Model is UNSUPPORTED for flight simulations because it lacks tool-calling capabilities.[/bold red]")
        sys.exit(1)
    else:
        console.print("[bold red]❌ Model check failed. Follow the fix hint above.[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    app()
