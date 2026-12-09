"""
Secure Configuration & Environment Management for AgentWorld Real Models.

Rules:
- Read keys ONLY from environment variables or gitignored .env file.
- Never hardcode, log, or commit keys.
- Redact secrets in logs, reports, and error messages.
- Model name always comes from configuration, never hardcoded in code.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


def _load_env_file(file_path: Optional[Path] = None):
    """Simple zero-dependency .env loader that populates os.environ without overwriting."""
    if file_path is None:
        # Search current working directory and ancestors up to 2 levels
        search_dirs = [Path.cwd(), Path.cwd().parent, Path(__file__).resolve().parents[2]]
        for d in search_dirs:
            candidate = d / ".env"
            if candidate.is_file():
                file_path = candidate
                break

    if file_path and file_path.is_file():
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, val = line.split("=", 1)
                        key = key.strip()
                        val = val.strip().strip("'\"")
                        if key and key not in os.environ:
                            os.environ[key] = val
        except Exception:
            pass


# Automatically load .env on module import
_load_env_file()


def validate_provider_url_safety(base_url: str, api_key: str, provider: str = "") -> None:
    """
    Safety check: Refuse to leak keys to unexpected or malicious third-party endpoints.
    - Google keys (AIza...) must only be sent to googleapis.com or localhost.
    - OpenAI keys (sk-...) must only be sent to openai.com or localhost, unless a custom endpoint is explicitly trusted.
    """
    if not api_key or not base_url:
        return

    lower_url = base_url.lower()
    is_local = "localhost" in lower_url or "127.0.0.1" in lower_url or "::1" in lower_url

    # Check Gemini / Google keys
    if api_key.startswith("AIza") and not is_local:
        if "googleapis.com" not in lower_url:
            raise ValueError(
                f"Provider URL safety violation: Refusing to send Gemini API key to non-Google host '{base_url}'"
            )

    # Check OpenAI keys
    if (api_key.startswith("sk-") or "proj-" in api_key) and not is_local:
        trusted_hosts = ["openai.com", "azure.com", "openrouter.ai", "together.xyz", "groq.com"]
        if not any(h in lower_url for h in trusted_hosts):
            # If user explicitly set ALLOW_UNVERIFIED_BASE_URL=1, allow
            if os.getenv("ALLOW_UNVERIFIED_BASE_URL", "0") != "1":
                raise ValueError(
                    f"Provider URL safety violation: Refusing to send OpenAI API key to untrusted endpoint '{base_url}'. "
                    "Set ALLOW_UNVERIFIED_BASE_URL=1 to override."
                )


def redact_secrets(text: str) -> str:
    """
    Redact API keys, tokens, and authorization headers from strings and error messages.
    """
    if not text:
        return text

    # Redact common key prefixes: sk-..., AIza..., Bearer ..., x-api-key: ...
    patterns = [
        (r"(Bearer\s+)[A-Za-z0-9_\-\.]{8,}", r"\1[REDACTED_BEARER_TOKEN]"),
        (r"(x-api-key\s*[:=]\s*)[A-Za-z0-9_\-\.]{8,}", r"\1[REDACTED_API_KEY]"),
        (r"sk-[A-Za-z0-9_\-]{15,}", "[REDACTED_OPENAI_KEY]"),
        (r"AIza[0-9A-Za-z\-_]{20,}", "[REDACTED_GEMINI_KEY]"),
        (r"AQ\.[A-Za-z0-9_\-]{15,}", "[REDACTED_KEY]"),
        (r"gsk_[A-Za-z0-9_\-]{20,}", "[REDACTED_GROQ_KEY]"),
        (r"ant-[A-Za-z0-9_\-]{20,}", "[REDACTED_ANTHROPIC_KEY]"),
    ]

    redacted = text
    for pattern, replacement in patterns:
        redacted = re.sub(pattern, replacement, redacted, flags=re.IGNORECASE)

    # Also check if any known env key matches and mask it (full and prefixes/suffixes)
    for env_key in ("LLM_API_KEY", "LLM_COMPARE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        val = os.getenv(env_key)
        if val and len(val) >= 6:
            redacted = redacted.replace(val, f"[{env_key}_REDACTED]")
            # Also catch prefix/suffix if >= 6 chars
            if len(val) >= 12:
                redacted = redacted.replace(val[:8], "[REDACTED_PREFIX]")
                redacted = redacted.replace(val[-8:], "[REDACTED_SUFFIX]")

    return redacted


class LLMConfig(BaseModel):
    provider: str = Field(default="openai", description="openai, anthropic, gemini, groq, ollama")
    base_url: str = Field(default="https://api.openai.com/v1")
    model: str = Field(default="gpt-4o-mini")
    api_key: str = Field(default="")
    temperature: float = Field(default=0.0)
    max_cost: float = Field(default=2.00)
    timeout_seconds: float = Field(default=60.0)
    max_steps_per_day: int = Field(default=10)
    max_total_steps: int = Field(default=30)

    def __repr__(self) -> str:
        # Safe repr that hides api_key
        return (
            f"LLMConfig(provider='{self.provider}', base_url='{self.base_url}', "
            f"model='{self.model}', api_key='***REDACTED***', temperature={self.temperature})"
        )

    def __str__(self) -> str:
        return self.__repr__()


def get_llm_config(compare: bool = False) -> LLMConfig:
    """
    Retrieve LLM configuration from environment variables or .env.
    If compare=True, retrieves the comparison model settings (LLM_COMPARE_*).
    """
    prefix = "LLM_COMPARE_" if compare else "LLM_"

    provider = os.getenv(f"{prefix}PROVIDER") or ("gemini" if compare else os.getenv("LLM_PROVIDER") or "openai")
    base_url = (
        os.getenv(f"{prefix}BASE_URL")
        or ("https://generativelanguage.googleapis.com/v1beta/openai" if compare else os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1")
    )
    model = (
        os.getenv(f"{prefix}MODEL")
        or ("gemini-2.5-flash" if compare else os.getenv("LLM_MODEL") or "gpt-4o-mini")
    )
    api_key = (
        os.getenv(f"{prefix}API_KEY")
        or (os.getenv("LLM_API_KEY") if not compare else None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("GEMINI_API_KEY")
        or ""
    )

    temp_str = os.getenv("LLM_TEMPERATURE", "0.0")
    try:
        temperature = float(temp_str)
    except ValueError:
        temperature = 0.0

    cost_str = os.getenv("LLM_MAX_COST", "2.00")
    try:
        max_cost = float(cost_str)
    except ValueError:
        max_cost = 2.00

    return LLMConfig(
        provider=provider.lower().strip(),
        base_url=base_url.strip(),
        model=model.strip(),
        api_key=api_key.strip(),
        temperature=temperature,
        max_cost=max_cost,
    )
