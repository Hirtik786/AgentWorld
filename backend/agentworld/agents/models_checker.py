"""
Model Diagnostics and Tool-Calling Checker for AgentWorld.

Verifies:
1. Network connectivity and latency (ms)
2. Authentication validity
3. Native tool-calling (function calling) capabilities
"""

from __future__ import annotations

import json
import time
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

from agentworld.config import LLMConfig, is_local_url, redact_secrets, validate_http_url, validate_provider_url_safety


class ModelCheckResult:
    def __init__(
        self,
        model: str,
        provider: str,
        base_url: str,
        latency_ms: float = 0.0,
        tool_calling_supported: bool = False,
        status: str = "success",
        message: str = "",
        fix_hint: Optional[str] = None,
        raw_response: Optional[Dict[str, Any]] = None,
    ):
        self.model = model
        self.provider = provider
        self.base_url = base_url
        self.latency_ms = latency_ms
        self.tool_calling_supported = tool_calling_supported
        self.status = status
        self.message = redact_secrets(message)
        self.fix_hint = redact_secrets(fix_hint or "")
        self.raw_response = raw_response

    @property
    def is_ready(self) -> bool:
        return self.status == "success" and self.tool_calling_supported

    def __repr__(self) -> str:
        return (
            f"ModelCheckResult(model='{self.model}', status='{self.status}', "
            f"tool_calling={self.tool_calling_supported}, latency={self.latency_ms:.1f}ms)"
        )


def check_model_support(config: LLMConfig) -> ModelCheckResult:
    """
    Sends a tiny harmless ping request with a function tool definition to test
    latency and tool-calling support.
    """
    if not config.api_key and not is_local_url(config.base_url):
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message="No API key provided in LLM_API_KEY or .env file.",
            fix_hint="Add LLM_API_KEY=your_key in your .env file or environment variables.",
        )

    try:
        validate_http_url(config.base_url, label="provider base URL")
        validate_provider_url_safety(config.base_url, config.api_key, config.provider)
    except ValueError as e:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message=str(e),
            fix_hint="Ensure LLM_BASE_URL uses https:// and points to the expected provider host.",
        )

    # 1. Native Anthropic Provider Check
    if config.provider == "anthropic":
        return _check_anthropic_model(config)

    # 2. OpenAI-Compatible Provider Check (OpenAI, Gemini OpenAI endpoint, Groq, Ollama, vLLM)
    return _check_openai_compatible_model(config)


def _check_anthropic_model(config: LLMConfig) -> ModelCheckResult:
    endpoint = f"{config.base_url.rstrip('/')}/v1/messages"
    payload = {
        "model": config.model,
        "max_tokens": 128,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": "Call ping_tool with message 'pong' immediately to verify function calling.",
            }
        ],
        "tools": [
            {
                "name": "ping_tool",
                "description": "Verification tool",
                "input_schema": {
                    "type": "object",
                    "properties": {"message": {"type": "string"}},
                    "required": ["message"],
                },
            }
        ],
    }

    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "x-api-key": config.api_key,
        "anthropic-version": "2023-06-01",
        "User-Agent": "AgentWorld-Diagnostics/1.0",
    }

    start = time.perf_counter()
    req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=config.timeout_seconds) as resp:
            latency_ms = (time.perf_counter() - start) * 1000.0
            body = resp.read().decode("utf-8")
            res_json = json.loads(body)
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message=f"Anthropic API error (HTTP {e.code}): {err}",
            fix_hint="Verify LLM_API_KEY and check if your Anthropic account has access to this model.",
        )
    except Exception as e:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message=f"Connection failed: {str(e)}",
            fix_hint=f"Verify network connectivity and base URL ({config.base_url}).",
        )

    # Check for tool_use in response content
    content_blocks = res_json.get("content", [])
    has_tool_use = any(b.get("type") == "tool_use" for b in content_blocks)

    if has_tool_use:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            latency_ms=latency_ms,
            tool_calling_supported=True,
            status="success",
            message=f"Model successfully executed tool call in {latency_ms:.1f}ms.",
            raw_response=res_json,
        )
    else:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            latency_ms=latency_ms,
            tool_calling_supported=False,
            status="unsupported",
            message=f"Model responded but failed to call ping_tool (returned plain text instead).",
            fix_hint="This model does not reliably support tool-calling. Use claude-3-5-sonnet or higher.",
            raw_response=res_json,
        )


def _check_openai_compatible_model(config: LLMConfig) -> ModelCheckResult:
    endpoint = f"{config.base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": config.model,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": "You must call the ping_tool function with arguments {\"message\": \"pong\"} right now.",
            }
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "ping_tool",
                    "description": "Diagnostic verification tool",
                    "parameters": {
                        "type": "object",
                        "properties": {"message": {"type": "string"}},
                        "required": ["message"],
                    },
                },
            }
        ],
        "tool_choice": "auto",
    }

    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config.api_key}",
        "User-Agent": "AgentWorld-Diagnostics/1.0",
    }

    start = time.perf_counter()
    req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=config.timeout_seconds) as resp:
            latency_ms = (time.perf_counter() - start) * 1000.0
            body = resp.read().decode("utf-8")
            res_json = json.loads(body)
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        fix = "Verify your LLM_API_KEY and LLM_BASE_URL."
        if e.code == 401:
            fix = "Invalid API Key. Update LLM_API_KEY in your .env file."
        elif e.code == 404:
            fix = f"Model '{config.model}' was not found at {config.base_url}."
        elif e.code == 429:
            fix = "Rate limit or quota exceeded. Check account credits."

        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message=f"HTTP Error {e.code}: {err}",
            fix_hint=fix,
        )
    except Exception as e:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message=f"Connection failed: {str(e)}",
            fix_hint=f"Verify network connectivity and base URL ({config.base_url}).",
        )

    choices = res_json.get("choices", [])
    if not choices:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            status="error",
            tool_calling_supported=False,
            message="LLM returned empty choices list.",
            fix_hint="Check if model has available context or hit content moderation filters.",
        )

    msg = choices[0].get("message", {})
    tool_calls = msg.get("tool_calls", [])

    if tool_calls and len(tool_calls) > 0:
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            latency_ms=latency_ms,
            tool_calling_supported=True,
            status="success",
            message=f"Tool-calling confirmed: executed ping_tool in {latency_ms:.1f}ms.",
            raw_response=res_json,
        )
    else:
        content = msg.get("content", "")
        return ModelCheckResult(
            model=config.model,
            provider=config.provider,
            base_url=config.base_url,
            latency_ms=latency_ms,
            tool_calling_supported=False,
            status="unsupported",
            message=f"Model returned plain text ('{content[:80]}...') instead of invoking ping_tool.",
            fix_hint=(
                f"Model '{config.model}' does not support or ignored tool-calling. "
                "Switch to a tool-calling capable model (e.g. gpt-4o, gpt-4o-mini, gemini-2.5-flash, llama-3.1-70b)."
            ),
            raw_response=res_json,
        )
