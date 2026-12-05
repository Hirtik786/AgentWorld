"""
Simulated Clock Engine for AgentWorld.
Operates strictly in integer seconds.
Maintains deterministic tie-breaking: (at_time, priority, event_id).
"""

from __future__ import annotations

import heapq
from typing import Any, Callable, Dict, List, NamedTuple, Optional


class ScheduledItem(NamedTuple):
    at_time: int
    priority: int  # lower value = higher priority (e.g. 0 before 10)
    event_id: str
    payload: Any

    def __lt__(self, other: ScheduledItem) -> bool:
        if self.at_time != other.at_time:
            return self.at_time < other.at_time
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.event_id < other.event_id


class SimulatedClock:
    """Deterministic discrete event clock for multi-day simulations."""

    def __init__(self, initial_time: int = 0):
        self._current_time = initial_time
        self._heap: List[ScheduledItem] = []
        self._cancelled_ids: set[str] = set()
        self._listeners: List[Callable[[int], None]] = []

    @property
    def current_time(self) -> int:
        return self._current_time

    def add_time_listener(self, callback: Callable[[int], None]) -> None:
        self._listeners.append(callback)

    def schedule(
        self,
        at_time: int,
        event_id: str,
        priority: int = 0,
        payload: Any = None,
    ) -> ScheduledItem:
        """Schedule an event at an exact future integer second."""
        if at_time < self._current_time:
            raise ValueError(
                f"Cannot schedule event in the past (target: {at_time}, current: {self._current_time})"
            )
        item = ScheduledItem(at_time=at_time, priority=priority, event_id=event_id, payload=payload)
        heapq.heappush(self._heap, item)
        return item

    def cancel(self, event_id: str) -> None:
        """Mark an event as cancelled so it will not fire when due."""
        self._cancelled_ids.add(event_id)

    def advance(self, to: int) -> List[ScheduledItem]:
        """Advance time to target integer second, firing all due events in exact deterministic order."""
        if to < self._current_time:
            raise ValueError(f"Cannot advance clock backwards (target: {to}, current: {self._current_time})")

        fired: List[ScheduledItem] = []
        while self._heap and self._heap[0].at_time <= to:
            item = heapq.heappop(self._heap)
            if item.event_id in self._cancelled_ids:
                continue

            self._current_time = item.at_time
            for listener in self._listeners:
                listener(self._current_time)
            fired.append(item)

        self._current_time = to
        for listener in self._listeners:
            listener(self._current_time)
        return fired

    def advance_by(self, seconds: int) -> List[ScheduledItem]:
        return self.advance(self._current_time + seconds)

    def peek_next(self) -> Optional[ScheduledItem]:
        while self._heap and self._heap[0].event_id in self._cancelled_ids:
            heapq.heappop(self._heap)
        return self._heap[0] if self._heap else None

    def pending_count(self) -> int:
        return len([item for item in self._heap if item.event_id not in self._cancelled_ids])
