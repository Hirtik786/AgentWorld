"""
Universal REST Agent Adapter for AgentWorld.
Connects to external AI agents exposing a POST /act endpoint:
Input:  {"observation": {...}, "tools": [...]}
Output: {"tool_call": {"name": "...", "arguments": {...}}} OR {"message": "..."}
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional
import urllib.request
import urllib.error
from agentworld.agents.protocol import normalize_agent_reply
from agentworld.config import redact_secrets, validate_http_url


class RESTAdapterError(Exception):
    def __init__(self, message: str, fix_hint: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.fix_hint = fix_hint or "Verify your agent's server logs and endpoint schema."


class RESTAgentAdapter:
    def __init__(self, endpoint_url: str, auth_token: Optional[str] = None, timeout_seconds: float = 5.0):
        self.endpoint_url = endpoint_url
        self.auth_token = auth_token
        self.timeout_seconds = timeout_seconds

    def act(self, observation: Dict[str, Any], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send observation and available tools to the agent endpoint and parse action."""
        try:
            validate_http_url(self.endpoint_url, label="REST endpoint URL")
        except ValueError as e:
            raise RESTAdapterError(redact_secrets(str(e))) from e

        payload = {
            "observation": observation,
            "tools": tools,
        }
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "AgentWorld-UniversalAdapter/1.0",
        }
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        req = urllib.request.Request(self.endpoint_url, data=data, headers=headers, method="POST")

        start_time = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                latency_ms = (time.perf_counter() - start_time) * 1000.0
                body = response.read().decode("utf-8")
                status_code = response.getcode()
        except urllib.error.HTTPError as e:
            err_body = redact_secrets(e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else "")
            if e.code == 401 or e.code == 403:
                raise RESTAdapterError(
                    f"Authentication failed (HTTP {e.code}): {err_body}",
                    fix_hint="Check your Bearer token or authorization headers in the agent connection settings.",
                )
            elif e.code >= 500:
                raise RESTAdapterError(
                    f"Agent server returned internal error (HTTP {e.code}): {err_body}",
                    fix_hint="Check your agent server console logs for stack traces or unhandled exceptions.",
                )
            else:
                raise RESTAdapterError(
                    f"Agent endpoint returned error (HTTP {e.code}): {err_body}",
                    fix_hint="Ensure your agent handles POST /act with the {observation, tools} JSON body.",
                )
        except urllib.error.URLError as e:
            raise RESTAdapterError(
                f"Connection refused or unreachable: {redact_secrets(str(e.reason))}",
                fix_hint=f"Verify that your agent is running and accessible at {self.endpoint_url}.",
            )
        except Exception as e:
            raise RESTAdapterError(
                f"Request failed: {redact_secrets(str(e))}",
                fix_hint="Check network connectivity and ensure the URL is formatted correctly.",
            )

        try:
            parsed = json.loads(body)
        except Exception:
            raise RESTAdapterError(
                f"Agent returned non-JSON response: '{body[:100]}...'",
                fix_hint="Ensure your endpoint returns application/json containing 'tool_call' or 'message'.",
            )

        if not isinstance(parsed, dict):
            raise RESTAdapterError(
                f"Agent returned invalid JSON root (expected object, got {type(parsed).__name__}).",
                fix_hint="Format your response as a JSON object: {\"tool_call\": {\"tool\": \"...\", \"arguments\": {...}}} or {\"action\": \"...\", \"args\": {...}}",
            )

        norm = normalize_agent_reply(parsed)
        if norm is None:
            raise RESTAdapterError(
                f"Missing expected response keys in: {list(parsed.keys())}",
                fix_hint="Your agent must return either {\"tool_call\": {\"tool\": \"...\", \"arguments\": {...}}}, {\"action\": \"...\", \"args\": {...}}, or {\"message\": \"...\"}.",
            )

        # Output canonical representation while preserving raw and latency
        result: Dict[str, Any] = {}
        if norm["type"] == "tool_call":
            result["tool_call"] = {
                "name": norm["tool"],
                "tool": norm["canonical_tool"],
                "arguments": norm["arguments"],
            }
        else:
            result["message"] = norm["message"]

        result["_latency_ms"] = latency_ms
        result["_raw"] = parsed
        return result
