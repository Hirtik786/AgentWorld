"""
Base Adapter Interface and Domain Event Emitter.
Adapters read and write ONLY the world DB and emit domain events to the Event Bus.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Callable, Dict, List, Optional
from sqlalchemy.orm import Session
from ..world.models import ActionModel, EventModel


class AdapterError(Exception):
    """Base exception for all adapter errors."""

    def __init__(self, message: str, code: str = "adapter_error", status_code: int = 400, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": {
                "message": self.message,
                "type": self.code,
                "status_code": self.status_code,
                **self.details,
            }
        }


class BaseAdapter:
    """Base adapter operating directly on the World DB session."""

    def __init__(self, session: Session, run_id: str, get_sim_time: Callable[[], int]):
        self.session = session
        self.run_id = run_id
        self.get_sim_time = get_sim_time
        self.event_emitter: Optional[Callable[[str, Dict[str, Any]], None]] = None

    def set_event_emitter(self, emitter: Callable[[str, Dict[str, Any]], None]) -> None:
        self.event_emitter = emitter

    def emit_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Emit a domain event for the rules engine and live animation stream."""
        if self.event_emitter:
            self.event_emitter(event_type, payload)
        else:
            # Fallback persist to events table
            sim_time = self.get_sim_time()
            evt = EventModel(
                id=f"evt_{sim_time}_{event_type}_{uuid.uuid4().hex[:8]}",
                run_id=self.run_id,
                at_sim_time=sim_time,
                priority=10,
                event_type=event_type,
                source=self.__class__.__name__,
                payload_json=json.dumps(payload),
                status="processed",
                processed_at_sim=sim_time,
            )
            self.session.add(evt)
