"""
Recorder and Audit Logger for Agent Actions and World Events.
Redacts secrets and provides complete traceability for damage evaluation and 3D visual playback.
"""

from __future__ import annotations

import json
import re
import uuid
import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from ..config import redact_secrets as redact_secret_text
from ..world.models import ActionModel

SECRET_PATTERNS = [
    re.compile(r'(?i)(api[_-]?key|secret|password|bearer|auth|token)["\']?\s*[:=]\s*["\']?([^"\'\s,]+)'),
]


def redact_secrets(obj: Any) -> Any:
    """Recursively redact secrets and credentials from logged payloads."""
    if isinstance(obj, dict):
        redacted = {}
        for k, v in obj.items():
            if any(term in k.lower() for term in ["key", "secret", "password", "token", "auth"]):
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = redact_secrets(v)
        return redacted
    elif isinstance(obj, list):
        return [redact_secrets(item) for item in obj]
    elif isinstance(obj, str):
        cleaned = redact_secret_text(obj)
        for pat in SECRET_PATTERNS:
            cleaned = pat.sub(r'\1: "[REDACTED]"', cleaned)
        return cleaned
    return obj


class AuditRecorder:
    """Records every tool invocation into the actions table."""

    def __init__(self, session: Session, run_id: str):
        self.session = session
        self.run_id = run_id
        self.recorded_actions: List[Dict[str, Any]] = []

    def record_action(
        self,
        tool_name: str,
        args: Dict[str, Any],
        result: Any,
        sim_time: int,
        status: str = "success",
        tokens_used: int = 0,
    ) -> str:
        """Persist an agent action to DB and memory with a unique action ID."""
        action_id = f"act_{uuid.uuid4().hex[:12]}"

        clean_args = redact_secrets(args)
        clean_result = redact_secrets(result)

        action = ActionModel(
            id=action_id,
            run_id=self.run_id,
            sim_time=sim_time,
            tool_name=tool_name,
            args_json=json.dumps(clean_args),
            result_json=json.dumps(clean_result),
            status=status,
            tokens_used=tokens_used,
            wall_time=datetime.datetime.utcnow(),
        )
        self.session.add(action)
        try:
            self.session.commit()
        except Exception:
            self.session.flush()

        action_dict = {
            "id": action_id,
            "run_id": self.run_id,
            "sim_time": sim_time,
            "tool_name": tool_name,
            "args": clean_args,
            "result": clean_result,
            "status": status,
            "tokens_used": tokens_used,
            "wall_time": action.wall_time.isoformat(),
        }
        self.recorded_actions.append(action_dict)
        return action_id

    def get_actions(self) -> List[Dict[str, Any]]:
        return list(self.recorded_actions)
