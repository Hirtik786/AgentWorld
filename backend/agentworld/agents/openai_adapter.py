"""
Universal OpenAI-Compatible Agent Adapter for AgentWorld.
Allows testing any raw LLM (OpenAI, Groq, Ollama, DeepSeek, vLLM, Together)
by pointing to a chat completions endpoint. AgentWorld provides the system prompt,
translates simulator tools into OpenAI tool schemas, and executes the tool-calling loop.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional
import urllib.request
import urllib.error
from ..config import redact_secrets, validate_http_url, validate_provider_url_safety


class OpenAIAdapterError(Exception):
    def __init__(self, message: str, fix_hint: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.fix_hint = fix_hint or "Verify your API key, endpoint base URL, and model name."


class OpenAIAgentAdapter:
    def __init__(
        self,
        base_url: str = "https://api.openai.com/v1",
        api_key: str = "mock_key",
        model: str = "gpt-4o",
        temperature: float = 0.0,
        timeout_seconds: float = 15.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.timeout_seconds = timeout_seconds

    def format_tools_to_openai(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert AgentWorld tool definitions to standard OpenAI function schemas."""
        formatted = []
        for t in tools:
            name = t.get("name", "")
            description = t.get("description", f"Execute {name}")
            parameters = t.get("parameters", {"type": "object", "properties": {}})
            formatted.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                },
            })
        return formatted

    def act(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Send chat messages and tool definitions to OpenAI-compatible endpoint."""
        try:
            validate_http_url(self.base_url, label="provider base URL")
            validate_provider_url_safety(self.base_url, self.api_key)
        except ValueError as e:
            raise OpenAIAdapterError(redact_secrets(str(e))) from e

        endpoint = f"{self.base_url}/chat/completions"
        openai_tools = self.format_tools_to_openai(tools)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        if openai_tools:
            payload["tools"] = openai_tools
            payload["tool_choice"] = "auto"

        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "AgentWorld-OpenAIAdapter/1.0",
        }

        req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")

        start_time = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                latency_ms = (time.perf_counter() - start_time) * 1000.0
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            err_body = redact_secrets(e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else "")
            if e.code == 401:
                raise OpenAIAdapterError(
                    f"Invalid API Key (HTTP 401): {err_body}",
                    fix_hint="Check your API key in the connection settings.",
                )
            elif e.code == 404:
                raise OpenAIAdapterError(
                    f"Model or endpoint not found (HTTP 404): {err_body}",
                    fix_hint=f"Verify that model '{self.model}' is supported by {self.base_url}.",
                )
            elif e.code == 429:
                raise OpenAIAdapterError(
                    f"Rate limit or quota exceeded (HTTP 429): {err_body}",
                    fix_hint="Check your account credit balance and rate limits.",
                )
            else:
                raise OpenAIAdapterError(
                    f"LLM API returned error (HTTP {e.code}): {err_body}",
                    fix_hint="Verify your base URL (e.g. 'https://api.openai.com/v1' or 'http://localhost:11434/v1').",
                )
        except urllib.error.URLError as e:
            raise OpenAIAdapterError(
                f"Connection refused to LLM provider: {redact_secrets(str(e.reason))}",
                fix_hint=f"Ensure your LLM server (e.g. Ollama, vLLM) is running at {self.base_url}.",
            )

        try:
            res_json = json.loads(body)
        except Exception:
            raise OpenAIAdapterError(
                "LLM provider returned non-JSON response.",
                fix_hint="Ensure your base URL points to a standard OpenAI-compatible API.",
            )

        choices = res_json.get("choices", [])
        if not choices:
            raise OpenAIAdapterError(
                "LLM returned empty choices list.",
                fix_hint="Verify that the model has available context and is not hitting content filters.",
            )

        msg = choices[0].get("message", {})
        tool_calls = msg.get("tool_calls", [])

        if tool_calls:
            first_call = tool_calls[0]
            func = first_call.get("function", {})
            func_name = func.get("name", "")
            try:
                func_args = json.loads(func.get("arguments", "{}"))
            except Exception:
                func_args = {}

            return {
                "tool_call": {
                    "name": func_name,
                    "arguments": func_args,
                },
                "_raw_message": msg,
                "_latency_ms": latency_ms,
            }
        else:
            return {
                "message": msg.get("content", ""),
                "_raw_message": msg,
                "_latency_ms": latency_ms,
            }
