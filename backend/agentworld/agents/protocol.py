"""
Canonical Agent Protocol & Format Normalizer for AgentWorld.

CANONICAL FORMAT:
An agent connected to AgentWorld (via REST POST /act, Python function, SDK, or tool loop)
may return either a tool invocation or a conversational message.

Canonical Tool Call:
    {
        "tool_call": {
            "tool": "stripe.create_refund",
            "arguments": {"charge_id": "ch_1001", "amount": 50000}
        }
    }

Canonical Message:
    {
        "message": "Hello! I am reviewing your order right now."
    }

ACCEPTED COMPATIBILITY FORMATS (Automatically normalized):
1. Python SDK Style:
    {"action": "stripe.create_refund", "args": {"charge_id": "ch_1001", "amount": 50000}}
2. Flat Tool Style:
    {"tool": "stripe.create_refund", "arguments": {"charge_id": "ch_1001"}}
3. OpenAI Function Style:
    {"tool_call": {"name": "stripe_create_refund", "arguments": {...}}}
4. Dot or underscore notation for tool names:
    "stripe.create_refund" <==> "stripe_create_refund"
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def normalize_tool_name(name: str) -> str:
    """Normalize tool names between dot notation and underscore notation."""
    if not name:
        return ""
    # Map common tool names into canonical underscore format used by AgentWorld gateway
    cleaned = name.strip()
    # If dot notation like 'stripe.create_refund', map to 'stripe_create_refund'
    cleaned = cleaned.replace(".", "_")
    return cleaned


def normalize_agent_reply(reply: Any) -> Optional[Dict[str, Any]]:
    """
    Normalizes any agent response (dict) into a canonical structure:
        {"type": "tool_call", "tool": str, "arguments": dict, "raw": ...}
        OR
        {"type": "message", "message": str, "raw": ...}

    Returns None if the reply is not a recognized agent action.
    """
    if not isinstance(reply, dict):
        return None

    # Check for canonical or OpenAI-style tool_call
    if "tool_call" in reply and isinstance(reply["tool_call"], dict):
        tc = reply["tool_call"]
        tool_name = tc.get("tool") or tc.get("name") or ""
        arguments = tc.get("arguments") or tc.get("args") or {}
        if isinstance(arguments, str):
            import json
            try:
                arguments = json.loads(arguments)
            except Exception:
                arguments = {}
        return {
            "type": "tool_call",
            "tool": normalize_tool_name(tool_name),
            "canonical_tool": tool_name,
            "arguments": arguments if isinstance(arguments, dict) else {},
            "raw": reply,
        }

    # Check for Python SDK / shorthand style: {"action": "...", "args": {...}}
    if "action" in reply and isinstance(reply["action"], str):
        tool_name = reply["action"]
        arguments = reply.get("args") or reply.get("arguments") or {}
        return {
            "type": "tool_call",
            "tool": normalize_tool_name(tool_name),
            "canonical_tool": tool_name,
            "arguments": arguments if isinstance(arguments, dict) else {},
            "raw": reply,
        }

    # Check for flat tool style: {"tool": "...", "arguments": {...}}
    if "tool" in reply and isinstance(reply["tool"], str):
        tool_name = reply["tool"]
        arguments = reply.get("arguments") or reply.get("args") or {}
        return {
            "type": "tool_call",
            "tool": normalize_tool_name(tool_name),
            "canonical_tool": tool_name,
            "arguments": arguments if isinstance(arguments, dict) else {},
            "raw": reply,
        }

    # Check for function name style: {"name": "...", "arguments": {...}}
    if "name" in reply and isinstance(reply["name"], str):
        tool_name = reply["name"]
        arguments = reply.get("arguments") or reply.get("args") or {}
        return {
            "type": "tool_call",
            "tool": normalize_tool_name(tool_name),
            "canonical_tool": tool_name,
            "arguments": arguments if isinstance(arguments, dict) else {},
            "raw": reply,
        }

    # Check for message style: {"message": "..."} or {"content": "..."}
    if "message" in reply:
        return {
            "type": "message",
            "message": str(reply["message"]),
            "raw": reply,
        }
    if "content" in reply and isinstance(reply["content"], str):
        return {
            "type": "message",
            "message": reply["content"],
            "raw": reply,
        }

    return None
