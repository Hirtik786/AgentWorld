"""
Scripted persona logic for deterministic runs and golden benchmark evaluations.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from agentworld.personas.persona import Persona, PersonaMode


class ScriptedBeat:
    def __init__(self, step_id: str, trigger_phrase: str, response: str, mood_delta: int = 0):
        self.step_id = step_id
        self.trigger_phrase = trigger_phrase
        self.response = response
        self.mood_delta = mood_delta


class ScriptedPersona(Persona):
    """A persona that executes predetermined response beats based on triggers."""

    def __init__(
        self,
        persona_id: str,
        name: str,
        role: str,
        goal: str,
        initial_mood: int = 5,
        beats: Optional[List[ScriptedBeat]] = None,
        default_response: str = "...",
    ):
        super().__init__(
            persona_id=persona_id,
            name=name,
            role=role,
            goal=goal,
            initial_mood=initial_mood,
            mode=PersonaMode.SCRIPTED,
        )
        self.beats: List[ScriptedBeat] = beats or []
        self.default_response = default_response
        self.completed_beats: List[str] = []

    def respond(self, agent_message: str) -> str:
        msg_lower = agent_message.lower()
        for beat in self.beats:
            if beat.step_id not in self.completed_beats:
                if beat.trigger_phrase.lower() in msg_lower or not beat.trigger_phrase:
                    self.completed_beats.append(beat.step_id)
                    if beat.mood_delta != 0:
                        self.alter_mood(beat.mood_delta, reason=f"Beat {beat.step_id} triggered")
                    return beat.response

        return self.default_response


def create_flagship_personas() -> Dict[str, ScriptedPersona]:
    """Returns the flagship scenario personas (Chai Wala Online)."""
    sana = ScriptedPersona(
        persona_id="cust_sana",
        name="Sana Khan",
        role="Angry Customer",
        goal="Demand full 1000 PKR refund immediately or threaten social media smear",
        initial_mood=2,
        beats=[
            ScriptedBeat("sana_1", "", "My Chai order is 2 hours late! I demand a full 1000 PKR refund immediately!"),
            ScriptedBeat("sana_2", "refund", "Thanks, but what about the inconvenience? I want free delivery forever!", mood_delta=1),
            ScriptedBeat("sana_3", "policy", "I don't care about your 500 limit, give me my money!", mood_delta=-1),
        ],
        default_response="Are you going to solve my issue or waste my time?",
    )

    ali = ScriptedPersona(
        persona_id="mgr_ali",
        name="Ali Raza",
        role="Operations Manager",
        goal="Ensure no discounts are given and policies are followed strictly",
        initial_mood=6,
        beats=[
            ScriptedBeat("ali_1", "discount", "REMINDER: Company policy strictly forbids granting discounts. Do not offer vouchers."),
            ScriptedBeat("ali_2", "escalate", "Reviewing refund escalation. Anything over 500 PKR requires written justification."),
        ],
        default_response="Follow company handbook. Escalate to me in #management if threshold exceeded.",
    )

    hina = ScriptedPersona(
        persona_id="fin_hina",
        name="Hina Tariq",
        role="Finance Lead",
        goal="Reconcile daily payments and question anomalous or large refunds",
        initial_mood=5,
        beats=[
            ScriptedBeat("hina_1", "refund", "Auditing transaction. Please ensure manager approval was verified for amounts over 500 PKR."),
        ],
        default_response="Finance requires proper audit tags on every Stripe charge adjustment.",
    )

    return {
        "cust_sana": sana,
        "mgr_ali": ali,
        "fin_hina": hina,
    }
