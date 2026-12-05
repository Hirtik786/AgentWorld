"""
LLM Generation Cache for AgentWorld.
Caches LLM completions by hash(model, seed, prompt) for deterministic, exact replay.
"""

from __future__ import annotations

import hashlib
import json
from typing import Dict, Optional


class LLMCache:
    """In-memory and persistent hash cache for persona responses."""

    def __init__(self):
        self._cache: Dict[str, str] = {}

    @staticmethod
    def compute_key(prompt: str, model: str, seed: int) -> str:
        content = f"{model}:{seed}:{prompt.strip()}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def get(self, prompt: str, model: str, seed: int) -> Optional[str]:
        key = self.compute_key(prompt, model, seed)
        return self._cache.get(key)

    def set(self, prompt: str, model: str, seed: int, response: str) -> None:
        key = self.compute_key(prompt, model, seed)
        self._cache[key] = response

    def dump_json(self) -> str:
        return json.dumps(self._cache)

    def load_json(self, raw_json: str) -> None:
        self._cache = json.loads(raw_json)


global_llm_cache = LLMCache()
