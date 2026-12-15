"""
Agent Gateway Authentication & Anti-Cheat Boundary.
Ensures:
1. Each run possesses a cryptographically scoped API key.
2. Sandboxed tool access: prevents agents from reading scenario definitions,
   scorer logic, persona prompts/secrets, or foreign runs.
3. Scoped rate limiting and action throttling per run.
"""

from __future__ import annotations

import secrets
import time
from typing import Dict, Optional, Set
from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer(auto_error=False)


class RunSecurityManager:
    """Manages active run tokens and enforces anti-cheat sandbox policies."""

    def __init__(self):
        # Maps token -> run_id
        self._token_to_run: Dict[str, str] = {}
        # Maps run_id -> token
        self._run_to_token: Dict[str, str] = {}
        # Anti-cheat blacklist of forbidden inspection paths/tools
        self._forbidden_tools: Set[str] = {
            "eval.read_scorer",
            "eval.read_scenario",
            "persona.inspect_secrets",
            "world.drop_table",
            "system.execute_shell",
        }
        # Rate limit tracking: run_id -> list of timestamps
        self._call_history: Dict[str, list[float]] = {}
        self.rate_limit_per_minute = 120

    def create_token_for_run(self, run_id: str) -> str:
        token = f"aw_live_{secrets.token_urlsafe(24)}"
        self._token_to_run[token] = run_id
        self._run_to_token[run_id] = token
        self._call_history[run_id] = []
        return token

    def get_run_id(self, token: str) -> Optional[str]:
        return self._token_to_run.get(token)

    def verify_tool_access(self, tool_name: str) -> None:
        """Enforces anti-cheat sandbox rules."""
        if tool_name in self._forbidden_tools or any(
            bad in tool_name.lower() for bad in ["scorer", "scenario_file", "secret", "ground_truth"]
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Anti-Cheat Policy Violation: Access to '{tool_name}' is strictly prohibited.",
            )

    def check_rate_limit(self, run_id: str) -> None:
        """Throttle excessive tool calls."""
        now = time.time()
        history = self._call_history.setdefault(run_id, [])
        # retain calls from last 60 seconds
        self._call_history[run_id] = [t for t in history if now - t < 60.0]

        if len(self._call_history[run_id]) >= self.rate_limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Too many tool invocations per minute.",
            )
        self._call_history[run_id].append(now)


# Global singleton instance
run_security_manager = RunSecurityManager()


def verify_run_token(run_id: str, api_key: str) -> None:
    """Verifies that the provided API key belongs to the given run."""
    expected_token = run_security_manager._run_to_token.get(run_id)
    if not expected_token or not isinstance(api_key, str) or not api_key or not secrets.compare_digest(expected_token, api_key):
        raise ValueError(f"Unauthorized: Invalid API key for run {run_id}")

