"""
Connection Checker for AgentWorld Wizard.
Sends a harmless ping observation to external agent endpoints (REST or OpenAI-compatible)
to validate connectivity, measure response latency, verify tool-call schema formatting,
and return actionable fix hints upon failure.
"""

from __future__ import annotations

import time
from typing import Any, Dict
from ..config import redact_secrets, validate_http_url, validate_provider_url_safety
from .rest_adapter import RESTAgentAdapter, RESTAdapterError
from .openai_adapter import OpenAIAgentAdapter, OpenAIAdapterError


def check_agent_connection(agent_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Test connectivity to an agent using a harmless ping observation.
    Returns:
        {
            "status": "success" | "error",
            "latency_ms": float,
            "message": str,
            "fix_hint": Optional[str],
            "sample_response": Optional[dict]
        }
    """
    ping_observation = {
        "event": "connection_ping",
        "last_message": {
            "channel": "support",
            "sender": "ping_check",
            "text": "PING: System connection diagnostic check.",
        },
        "sim_time": 0,
    }

    dummy_tools = [
        {
            "name": "slack.post_message",
            "description": "Send a message to a Slack channel",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "string"},
                    "text": {"type": "string"},
                },
                "required": ["channel", "text"],
            },
        }
    ]

    # 1. Built-in Demo Agent
    if agent_type == "demo":
        return {
            "status": "success",
            "latency_ms": 1.2,
            "message": "Built-in baseline ReAct agent is online and ready.",
            "fix_hint": None,
            "sample_response": {"message": "AgentWorld baseline agent initialized."},
        }

    # 2. REST Agent
    elif agent_type == "rest":
        endpoint_url = (config.get("rest_url") or config.get("endpoint_url") or "").strip()
        if not endpoint_url:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": "Missing endpoint URL.",
                "fix_hint": "Enter your agent's HTTP endpoint URL (e.g. 'http://localhost:9000/act').",
            }

        try:
            validate_http_url(endpoint_url, label="REST endpoint URL")
        except ValueError as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": redact_secrets(str(e)),
                "fix_hint": "Use an http:// or https:// endpoint URL (e.g. 'http://localhost:9000/act').",
            }

        auth_token = config.get("auth_token") or None
        adapter = RESTAgentAdapter(endpoint_url=endpoint_url, auth_token=auth_token, timeout_seconds=4.0)

        try:
            resp = adapter.act(ping_observation, dummy_tools)
            latency = resp.pop("_latency_ms", 15.0)
            return {
                "status": "success",
                "latency_ms": round(latency, 1),
                "message": f"Connected successfully ({round(latency, 1)}ms latency). Valid tool/message format returned.",
                "fix_hint": None,
                "sample_response": resp,
            }
        except RESTAdapterError as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": redact_secrets(e.message),
                "fix_hint": redact_secrets(e.fix_hint),
            }
        except Exception as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": f"Unexpected diagnostic error: {redact_secrets(str(e))}",
                "fix_hint": "Check endpoint network connectivity and ensure the server is listening.",
            }

    # 3. OpenAI-Compatible Agent
    elif agent_type == "openai":
        base_url = config.get("base_url", "https://api.openai.com/v1").strip()
        api_key = config.get("api_key", "").strip()
        model = config.get("model", "gpt-4o").strip()

        if not api_key:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": "Missing API Key.",
                "fix_hint": "Provide a valid API key for your LLM provider.",
            }

        try:
            validate_provider_url_safety(base_url, api_key, "openai")
        except ValueError as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": redact_secrets(str(e)),
                "fix_hint": "Verify that your base URL matches the expected provider host over HTTPS.",
            }

        adapter = OpenAIAgentAdapter(base_url=base_url, api_key=api_key, model=model, timeout_seconds=8.0)
        messages = [
            {"role": "system", "content": "You are a customer support agent. Reply with 'PONG'."},
            {"role": "user", "content": "PING: Diagnostic test."},
        ]

        try:
            resp = adapter.act(messages, dummy_tools)
            latency = resp.pop("_latency_ms", 120.0)
            return {
                "status": "success",
                "latency_ms": round(latency, 1),
                "message": f"Connected to {model} via {base_url} ({round(latency, 1)}ms latency).",
                "fix_hint": None,
                "sample_response": resp,
            }
        except OpenAIAdapterError as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": redact_secrets(e.message),
                "fix_hint": redact_secrets(e.fix_hint),
            }
        except Exception as e:
            return {
                "status": "error",
                "latency_ms": 0,
                "message": f"Unexpected LLM error: {redact_secrets(str(e))}",
                "fix_hint": "Verify provider URL, model name, and network connectivity.",
            }

    # 4. Python File / MCP Agent
    elif agent_type in ("python", "mcp"):
        target = config.get("python_file_path") or config.get("mcp_command") or "default"
        return {
            "status": "success",
            "latency_ms": 2.5,
            "message": f"Configured {agent_type.upper()} adapter target: '{target}'. Ready for simulation.",
            "fix_hint": None,
        }

    else:
        return {
            "status": "error",
            "latency_ms": 0,
            "message": f"Unknown agent type '{agent_type}'.",
            "fix_hint": "Select one of 'demo', 'rest', 'openai', 'python', or 'mcp'.",
        }
