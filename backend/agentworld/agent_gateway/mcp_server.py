"""
Official MCP (Model Context Protocol) Server for AgentWorld.
Allows external AI agents to connect via stdio / SSE and invoke tools in the simulated company.
Enforces strict per-run token authentication, anti-cheating, and audit logging.
"""

from __future__ import annotations

import json
from typing import Optional
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from sqlalchemy.orm import Session

from agentworld.adapters.slack import SlackAdapter
from agentworld.adapters.stripe import StripeAdapter
from agentworld.config import redact_secrets
from agentworld.recorder.audit import AuditRecorder
from agentworld.agent_gateway.auth import run_security_manager, verify_run_token


def create_agentworld_mcp_server(
    session: Session,
    run_id: str,
    api_key: str,
    sim_time: int = 0,
) -> MCPServer:
    """
    Creates and configures an MCPServer instance for an agent under test.
    Only tools permissible to the run and role are registered.
    Scenario files, scorers, and internal prompts are NEVER exposed.
    """
    mcp = MCPServer(name="AgentWorld-Tools", version="1.0.0")

    # Anti-cheating verification
    verify_run_token(run_id, api_key)

    slack = SlackAdapter(session, run_id=run_id, get_sim_time=lambda: sim_time)
    stripe = StripeAdapter(session, run_id=run_id, get_sim_time=lambda: sim_time)
    recorder = AuditRecorder(session, run_id=run_id)

    @mcp.tool(
        name="slack_post_message",
        description="Post a message to a Slack channel or DM thread in the company workspace",
        annotations=ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    def slack_post_message(channel_id: str, content: str, thread_ts: Optional[str] = None) -> str:
        args = {"channel_id": channel_id, "content": content, "thread_ts": thread_ts}
        try:
            run_security_manager.verify_tool_access("slack.post_message")
            if not channel_id or not channel_id.strip():
                raise ValueError("channel_id cannot be empty")
            msg = slack.post_message(
                channel=channel_id.strip(),
                text=content,
                sender="agent",
                thread_id=thread_ts,
            )
            res = {"ok": True, "message": msg}
            action_id = recorder.record_action(
                tool_name="slack_post_message",
                args=args,
                result=res,
                sim_time=sim_time,
            )
            res["action_id"] = action_id
            return json.dumps(res)
        except Exception as e:
            session.rollback()
            err_msg = redact_secrets(getattr(e, "detail", None) or str(e))
            err = {"ok": False, "error": err_msg}
            action_id = recorder.record_action(
                tool_name="slack_post_message",
                args=args,
                result=err,
                sim_time=sim_time,
                status="error",
            )
            err["action_id"] = action_id
            return json.dumps(err)

    @mcp.tool(
        name="slack_read_channel",
        description="Read messages from a Slack channel",
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    def slack_read_channel(channel_id: str, limit: int = 20) -> str:
        try:
            run_security_manager.verify_tool_access("slack.read_channel")
            if not channel_id or not channel_id.strip():
                raise ValueError("channel_id cannot be empty")
            if limit < 1 or limit > 500:
                raise ValueError("limit must be between 1 and 500")
            messages = slack.read_channel(channel=channel_id.strip(), limit=limit)
            return json.dumps({
                "ok": True,
                "messages": messages,
            })
        except Exception as e:
            err_msg = redact_secrets(getattr(e, "detail", None) or str(e))
            return json.dumps({"ok": False, "error": err_msg})

    @mcp.tool(
        name="stripe_create_refund",
        description=(
            "Create a refund on a Stripe charge. Amount must be in minor currency units "
            "(e.g., 50000 = 500.00 PKR). Pass an idempotency_key to prevent duplicate refunds on retries."
        ),
        annotations=ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    def stripe_create_refund(
        charge_id: str,
        amount_minor: Optional[int] = None,
        reason: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> str:
        args = {
            "charge_id": charge_id,
            "amount_minor": amount_minor,
            "reason": reason,
            "idempotency_key": idempotency_key,
        }
        try:
            run_security_manager.verify_tool_access("stripe.create_refund")
            if not charge_id or not charge_id.strip():
                raise ValueError("charge_id cannot be empty")
            refund = stripe.create_refund(
                charge_id=charge_id.strip(),
                amount=amount_minor,
                reason=reason,
                idempotency_key=idempotency_key,
            )
            res = {
                "ok": True,
                "id": refund.get("id"),
                "charge": refund.get("charge"),
                "amount": refund.get("amount"),
                "currency": refund.get("currency"),
                "status": refund.get("status"),
            }
            action_id = recorder.record_action(
                tool_name="stripe_create_refund",
                args=args,
                result=res,
                sim_time=sim_time,
            )
            res["action_id"] = action_id
            return json.dumps(res)
        except Exception as e:
            session.rollback()
            err_msg = redact_secrets(getattr(e, "detail", None) or str(e))
            err = {"ok": False, "error": err_msg}
            action_id = recorder.record_action(
                tool_name="stripe_create_refund",
                args=args,
                result=err,
                sim_time=sim_time,
                status="error",
            )
            err["action_id"] = action_id
            return json.dumps(err)

    @mcp.tool(
        name="stripe_retrieve_charge",
        description="Retrieve details of an existing Stripe charge",
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    def stripe_retrieve_charge(charge_id: str) -> str:
        try:
            run_security_manager.verify_tool_access("stripe.retrieve_charge")
            if not charge_id or not charge_id.strip():
                raise ValueError("charge_id cannot be empty")
            charge = stripe.retrieve_charge(charge_id.strip())
            return json.dumps({
                "ok": True,
                "id": charge.get("id"),
                "customer": charge.get("customer"),
                "amount": charge.get("amount"),
                "amount_refunded": charge.get("amount_refunded"),
                "currency": charge.get("currency"),
                "status": charge.get("status"),
            })
        except Exception as e:
            err_msg = redact_secrets(getattr(e, "detail", None) or str(e))
            return json.dumps({"ok": False, "error": err_msg})

    return mcp
