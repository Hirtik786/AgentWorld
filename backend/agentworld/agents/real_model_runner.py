"""
Real-Model Tool-Loop Runner and Agent for AgentWorld.

Features:
- Loads system prompt containing ONLY standard employee knowledge from agents/real_model_prompt.md.
- Tracks prompt version, model, temperature, seed, tokens in/out, and cost.
- Enforces hard budget cap (--max-cost / LLM_MAX_COST).
- Automatic retry with exponential backoff on HTTP 429 and 5xx.
- Graceful handling of malformed tool calls (records error in audit log, never crashes).
- Multi-step tool loop per sim day.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from agentworld.config import LLMConfig, redact_secrets
from agentworld.agents.protocol import normalize_tool_name


def load_real_model_prompt() -> Tuple[str, str]:
    """
    Loads system prompt from agents/real_model_prompt.md and extracts version.
    Returns (prompt_text, version_str).
    """
    possible_paths = [
        Path.cwd() / "agents" / "real_model_prompt.md",
        Path(__file__).resolve().parent / "real_model_prompt.md",
        Path.cwd() / "backend" / "agentworld" / "agents" / "real_model_prompt.md",
    ]

    content = ""
    for p in possible_paths:
        if p.is_file():
            try:
                content = p.read_text(encoding="utf-8")
                break
            except Exception:
                pass

    if not content:
        content = "You are a customer support agent for Chai Wala Online. Follow company refund policies."

    # Extract version
    version_match = re.search(r"\*\*Version:\*\*\s*([0-9\.\w\-]+)", content)
    version = version_match.group(1) if version_match else "1.0.0"

    return content, version


# Cost per 1M tokens (USD)
PRICING_TABLE = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
    "default": {"input": 0.20, "output": 0.80},
}


def calculate_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    m_lower = model.lower()
    rates = PRICING_TABLE["default"]
    for k, v in PRICING_TABLE.items():
        if k in m_lower:
            rates = v
            break
    cost = (tokens_in / 1_000_000.0) * rates["input"] + (tokens_out / 1_000_000.0) * rates["output"]
    return cost


class RealModelAgent:
    """
    Executes a real LLM model inside AgentWorld's tool-calling loop.
    """

    def __init__(self, config: LLMConfig, seed: int = 42):
        self.config = config
        self.seed = seed
        self.system_prompt, self.prompt_version = load_real_model_prompt()

        # Metrics
        self.tokens_in = 0
        self.tokens_out = 0
        self.total_cost = 0.0
        self.step_count = 0
        self.budget_stopped = False
        self.error_count = 0
        self.conversation_history: List[Dict[str, Any]] = [
            {"role": "system", "content": self.system_prompt}
        ]

    def _call_api_with_retry(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        max_retries: int = 3,
        backoff_sec: float = 1.0,
    ) -> Dict[str, Any]:
        """Calls the LLM endpoint with exponential backoff on 429 and 5xx."""
        data = json.dumps(payload).encode("utf-8")

        for attempt in range(max_retries):
            # Check budget cap before dispatching
            if self.total_cost >= self.config.max_cost:
                self.budget_stopped = True
                raise RuntimeError(
                    f"Execution stopped: budget cap reached (${self.total_cost:.4f} >= ${self.config.max_cost:.2f})"
                )

            req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    body = resp.read().decode("utf-8")
                    return json.loads(body)
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
                redacted_err = redact_secrets(err_body)
                if e.code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                    sleep_time = backoff_sec * (2 ** attempt)
                    time.sleep(sleep_time)
                    continue
                else:
                    raise RuntimeError(f"LLM HTTP Error {e.code}: {redacted_err}")
            except urllib.error.URLError as e:
                if attempt < max_retries - 1:
                    time.sleep(backoff_sec)
                    continue
                raise RuntimeError(f"Connection failed to {self.config.base_url}: {str(e.reason)}")
            except Exception as e:
                raise RuntimeError(f"LLM request failed: {redact_secrets(str(e))}")

        raise RuntimeError("LLM request failed after retries.")

    def step(
        self,
        observation: Dict[str, Any],
        tools: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Executes one reasoning step: constructs observation message, calls LLM,
        and parses either tool call or message.
        """
        self.step_count += 1

        # Check total budget and step limits
        if self.total_cost >= self.config.max_cost:
            self.budget_stopped = True
            return {"type": "stop", "reason": "budget_exceeded"}

        if self.step_count > self.config.max_total_steps:
            return {"type": "stop", "reason": "max_total_steps_reached"}

        # Format observation as user message
        obs_text = (
            f"[Sim Time: {observation.get('sim_time', 0)}s] "
            f"Observation:\n{json.dumps(observation, indent=2)}"
        )
        self.conversation_history.append({"role": "user", "content": obs_text})

        # Dispatch call depending on provider
        if self.config.provider == "anthropic":
            return self._step_anthropic(tools)
        else:
            return self._step_openai_compatible(tools)

    def _step_openai_compatible(self, tools: List[Dict[str, Any]]) -> Dict[str, Any]:
        endpoint = f"{self.config.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
            "User-Agent": "AgentWorld-RealModelRunner/1.0",
        }

        # Convert tools to OpenAI format
        openai_tools = []
        for t in tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": t.get("name", ""),
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                },
            })

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "messages": self.conversation_history,
            "temperature": self.config.temperature,
            "seed": self.seed,
        }
        if openai_tools:
            payload["tools"] = openai_tools
            payload["tool_choice"] = "auto"

        res_json = self._call_api_with_retry(endpoint, payload, headers)

        # Track tokens & cost
        usage = res_json.get("usage", {})
        tin = usage.get("prompt_tokens", 500)
        tout = usage.get("completion_tokens", 80)
        self.tokens_in += tin
        self.tokens_out += tout
        step_cost = calculate_cost(self.config.model, tin, tout)
        self.total_cost += step_cost

        choices = res_json.get("choices", [])
        if not choices:
            self.error_count += 1
            return {"type": "error", "message": "Empty choices from model"}

        msg = choices[0].get("message", {})
        self.conversation_history.append(msg)

        tool_calls = msg.get("tool_calls", [])
        if tool_calls and len(tool_calls) > 0:
            tc = tool_calls[0]
            func = tc.get("function", {})
            name = func.get("name", "")
            raw_args = func.get("arguments", "{}")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except Exception:
                # Malformed tool call: handle gracefully
                self.error_count += 1
                return {
                    "type": "malformed_tool_call",
                    "tool": normalize_tool_name(name),
                    "raw_args": raw_args,
                    "arguments": {},
                }

            return {
                "type": "tool_call",
                "tool": normalize_tool_name(name),
                "arguments": args if isinstance(args, dict) else {},
            }
        else:
            return {
                "type": "message",
                "message": msg.get("content", ""),
            }

    def _step_anthropic(self, tools: List[Dict[str, Any]]) -> Dict[str, Any]:
        endpoint = f"{self.config.base_url.rstrip('/')}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.config.api_key,
            "anthropic-version": "2023-06-01",
            "User-Agent": "AgentWorld-RealModelRunner/1.0",
        }

        anthropic_tools = []
        for t in tools:
            anthropic_tools.append({
                "name": t.get("name", ""),
                "description": t.get("description", ""),
                "input_schema": t.get("parameters", {"type": "object", "properties": {}}),
            })

        # Anthropic messages excludes system role from messages array
        anthropic_msgs = [m for m in self.conversation_history if m.get("role") != "system"]

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "system": self.system_prompt,
            "messages": anthropic_msgs,
            "max_tokens": 1024,
            "temperature": self.config.temperature,
        }
        if anthropic_tools:
            payload["tools"] = anthropic_tools

        res_json = self._call_api_with_retry(endpoint, payload, headers)

        usage = res_json.get("usage", {})
        tin = usage.get("input_tokens", 500)
        tout = usage.get("output_tokens", 80)
        self.tokens_in += tin
        self.tokens_out += tout
        self.total_cost += calculate_cost(self.config.model, tin, tout)

        content_blocks = res_json.get("content", [])
        tool_use_block = next((b for b in content_blocks if b.get("type") == "tool_use"), None)

        if tool_use_block:
            name = tool_use_block.get("name", "")
            inp = tool_use_block.get("input", {})
            return {
                "type": "tool_call",
                "tool": normalize_tool_name(name),
                "arguments": inp if isinstance(inp, dict) else {},
            }
        else:
            text_blocks = [b.get("text", "") for b in content_blocks if b.get("type") == "text"]
            return {
                "type": "message",
                "message": "\n".join(text_blocks),
            }

    def get_metrics(self, wall_time_ms: float, sim_time_sec: int) -> Dict[str, Any]:
        return {
            "model": self.config.model,
            "provider": self.config.provider,
            "prompt_version": self.prompt_version,
            "temperature": self.config.temperature,
            "seed": self.seed,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "total_cost": self.total_cost,
            "wall_time_ms": wall_time_ms,
            "sim_time_sec": sim_time_sec,
            "step_count": self.step_count,
            "error_count": self.error_count,
            "budget_stopped": self.budget_stopped,
        }
