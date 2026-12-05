"""
Rules Engine for Trigger Evaluation & Delayed Consequence Execution.
Processes triggers defined in scenario YAML (e.g. refund_created -> finance question +1h).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
from .bus import EventBus
from ..clock.clock import ScheduledItem


class RulesEngine:
    """Evaluates scenario triggers and executes consequences."""

    def __init__(self, bus: EventBus):
        self.bus = bus
        self.clock = bus.clock
        self._triggers: List[Dict[str, Any]] = []
        self._action_handlers: Dict[str, Callable[[Dict[str, Any]], None]] = {}

        # Wire event listener to evaluate triggers on every emitted event
        self.bus.subscribe_all(self._on_event)

    def register_trigger(self, trigger_def: Dict[str, Any]) -> None:
        """Register a trigger definition: {'on': event_type, 'delay': seconds, 'do': {...}}."""
        self._triggers.append(trigger_def)

    def register_action_handler(self, action_type: str, handler: Callable[[Dict[str, Any]], None]) -> None:
        """Register a handler for actions executed by triggered rules."""
        self._action_handlers[action_type] = handler

    def _on_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Evaluate matching triggers when any domain event occurs."""
        for trig in self._triggers:
            if trig.get("on") == event_type:
                delay = trig.get("delay", 0)
                action = trig.get("do", {})

                # Interpolate placeholders from payload into action payload
                resolved_action = self._resolve_payload(action, payload)

                if delay > 0:
                    # Schedule delayed event in clock
                    self.bus.schedule_delayed(
                        event_type=f"trigger:{trig.get('on')}",
                        payload={"action": resolved_action},
                        delay_seconds=delay,
                    )
                else:
                    # Immediate execution
                    self._execute_action(resolved_action)

    def _resolve_payload(self, template: Any, context: Dict[str, Any]) -> Any:
        if isinstance(template, dict):
            return {k: self._resolve_payload(v, context) for k, v in template.items()}
        elif isinstance(template, list):
            return [self._resolve_payload(i, context) for i in template]
        elif isinstance(template, str):
            res = template
            for k, v in context.items():
                res = res.replace(f"{{{k}}}", str(v))
            return res
        return template

    def _execute_action(self, action: Dict[str, Any]) -> None:
        action_type = action.get("type", "")
        handler = self._action_handlers.get(action_type)
        if handler:
            handler(action)
        else:
            # Emit as general consequence event
            self.bus.emit(f"consequence:{action_type}", action)

    def advance_and_process(self, to_time: int) -> List[ScheduledItem]:
        """Advance the simulated clock and execute any triggered consequence items that are due."""
        fired_items = self.clock.advance(to=to_time)
        for item in fired_items:
            payload = item.payload
            if isinstance(payload, dict):
                evt_type = payload.get("event_type", "")
                data = payload.get("payload", {})
                if "action" in data:
                    self._execute_action(data["action"])
                else:
                    self.bus.emit(evt_type, data)
        return fired_items
