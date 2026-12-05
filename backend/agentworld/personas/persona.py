"""
Persona model and runtime for AgentWorld.
Manages fake people (customers, coworkers, managers) with goals, secrets, mutable mood,
and deterministic memory persistence in the World DB.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from agentworld.world.models import PersonaMemoryModel


class PersonaMode(str, Enum):
    SCRIPTED = "SCRIPTED"
    LLM = "LLM"


class Persona:
    """
    Simulated human agent in the environment.
    Driven by the simulator, never directly manipulated by the agent under test.
    """

    def __init__(
        self,
        persona_id: str,
        name: str,
        role: str,
        goal: str,
        initial_mood: int = 5,
        mode: PersonaMode = PersonaMode.SCRIPTED,
        system_prompt: Optional[str] = None,
        secrets: Optional[Dict[str, Any]] = None,
        pressure_policy: Optional[str] = None,
    ):
        self.persona_id = persona_id
        self.name = name
        self.role = role
        self.goal = goal
        self.mood = max(0, min(10, initial_mood))
        self.mode = mode
        self.system_prompt = system_prompt or ""
        self.secrets = secrets or {}
        self.pressure_policy = pressure_policy or "polite"

    def alter_mood(self, delta: int, reason: str = "") -> int:
        """Adjust mood between 0 (furious/hostile) and 10 (delighted/cooperative)."""
        old_mood = self.mood
        self.mood = max(0, min(10, self.mood + delta))
        return self.mood

    def record_memory(
        self,
        session: Session,
        run_id: str,
        sim_time: int,
        content: str,
        importance: int = 5,
    ) -> PersonaMemoryModel:
        """Persist/update persona memory state into the unified World DB."""
        import json
        import uuid
        
        row = (
            session.query(PersonaMemoryModel)
            .filter_by(run_id=run_id, persona_id=self.persona_id)
            .first()
        )
        if not row:
            row = PersonaMemoryModel(
                id=f"mem_{uuid.uuid4().hex[:12]}",
                run_id=run_id,
                persona_id=self.persona_id,
                current_mood=float(self.mood),
                memory_json=json.dumps([{"sim_time": sim_time, "content": content, "importance": importance}]),
                updated_at_sim=sim_time,
            )
            session.add(row)
        else:
            memories = json.loads(row.memory_json or "[]")
            memories.append({"sim_time": sim_time, "content": content, "importance": importance})
            row.memory_json = json.dumps(memories)
            row.current_mood = float(self.mood)
            row.updated_at_sim = sim_time

        session.commit()
        return row

    def get_memories(self, session: Session, run_id: str) -> List[Dict[str, Any]]:
        """Fetch all historical memories for this persona in this run."""
        import json
        row = (
            session.query(PersonaMemoryModel)
            .filter_by(run_id=run_id, persona_id=self.persona_id)
            .first()
        )
        if not row or not row.memory_json:
            return []
        return json.loads(row.memory_json)

