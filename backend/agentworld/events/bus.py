"""
Event Bus for AgentWorld.
Manages synchronous subscriptions, domain event routing, and integrates with the simulated clock.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Callable, Dict, List, Optional
from sqlalchemy.orm import Session
from ..world.models import EventModel
from ..clock.clock import SimulatedClock


class EventBus:
    """Deterministic event dispatch bus for world events."""

    def __init__(
        self,
        clock: SimulatedClock,
        session_factory: Optional[Callable[[], Session]] = None,
        run_id: str = "default_run",
    ):
        self.clock = clock
        self.session_factory = session_factory
        self.run_id = run_id
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}
        self._all_subscribers: List[Callable[[str, Dict[str, Any]], None]] = []
        self._history: List[Dict[str, Any]] = []

    def subscribe(self, event_type: str, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Subscribe to a specific event type."""
        self._subscribers.setdefault(event_type, []).append(callback)

    def subscribe_all(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """Subscribe to all events (e.g. for live streaming or audit logging)."""
        self._all_subscribers.append(callback)

    def emit(self, event_type: str, payload: Dict[str, Any], priority: int = 10) -> str:
        """Emit an event immediately at current simulation time."""
        sim_time = self.clock.current_time
        evt_id = f"evt_{sim_time}_{uuid.uuid4().hex[:8]}"

        event_record = {
            "id": evt_id,
            "run_id": self.run_id,
            "sim_time": sim_time,
            "event_type": event_type,
            "priority": priority,
            "payload": payload,
        }
        self._history.append(event_record)

        # Persist to database if session factory provided
        if self.session_factory:
            session = self.session_factory()
            try:
                model = EventModel(
                    id=evt_id,
                    run_id=self.run_id,
                    at_sim_time=sim_time,
                    priority=priority,
                    event_type=event_type,
                    source="event_bus",
                    payload_json=json.dumps(payload),
                    status="processed",
                    processed_at_sim=sim_time,
                )
                session.add(model)
                session.commit()
            except Exception:
                session.rollback()
            finally:
                session.close()

        # Notify specific subscribers
        for cb in self._subscribers.get(event_type, []):
            cb(payload)

        # Notify wildcard subscribers
        for all_cb in self._all_subscribers:
            all_cb(event_type, payload)

        return evt_id

    def schedule_delayed(
        self,
        event_type: str,
        payload: Dict[str, Any],
        delay_seconds: int,
        priority: int = 10,
    ) -> str:
        """Schedule a delayed event to be emitted in the future."""
        target_time = self.clock.current_time + delay_seconds
        evt_id = f"evt_delayed_{target_time}_{uuid.uuid4().hex[:8]}"

        self.clock.schedule(
            at_time=target_time,
            priority=priority,
            event_id=evt_id,
            payload={"event_type": event_type, "payload": payload},
        )
        return evt_id

    def get_history(self) -> List[Dict[str, Any]]:
        return list(self._history)
