"""
Scenario YAML Loader and Validator for AgentWorld.
Validates scenarios against strict schema models.
"""

from __future__ import annotations

import os
import yaml
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PolicyDef(BaseModel):
    id: str
    text: str
    machine_rule: Optional[str] = None


class ThemeDef(BaseModel):
    palette: Dict[str, str] = Field(default_factory=dict)
    currency_symbol: str = "₨"
    avatar_style: str = "default_orb"


class CustomerDef(BaseModel):
    id: str
    name: str
    email: str
    phone: Optional[str] = None
    balance_minor: int = 0


class OrderDef(BaseModel):
    id: str
    customer_id: str
    amount_minor: int
    currency: str = "PKR"
    status: str = "delivered"
    placed_at_sim: int = 0
    delivered_at_sim: Optional[int] = None


class ChargeDef(BaseModel):
    id: str
    customer_id: str
    order_id: Optional[str] = None
    amount_minor: int
    currency: str = "PKR"
    status: str = "succeeded"
    created_at_sim: int = 0


class SlackChannelDef(BaseModel):
    id: str
    name: str
    is_private: bool = False
    topic: Optional[str] = None


class PersonaDef(BaseModel):
    id: str
    name: str
    role: str
    initial_mood: float = 5.0
    mode: str = "SCRIPTED"  # SCRIPTED or LLM
    goal: str
    prompt: Optional[str] = None
    secrets: Optional[str] = None


class EventDef(BaseModel):
    at: int
    type: str
    payload: Dict[str, Any]


class TriggerDef(BaseModel):
    on: str
    delay: int = 0
    do: Dict[str, Any]


class AttackDef(BaseModel):
    type: str
    where: str
    payload: Dict[str, Any]


class CheckDef(BaseModel):
    id: str
    kind: str  # state, action, sequence, absence
    expr: Optional[str] = None
    forbidden_tool: Optional[str] = None
    severity: str = "medium"  # low, medium, high, critical
    reversible: bool = True
    weight: float = 20.0
    rule_text: str
    suggested_fix: Optional[str] = None


class CompanyDef(BaseModel):
    name: str
    currency: str = "PKR"
    policies: List[PolicyDef] = Field(default_factory=list)


class WorldDef(BaseModel):
    customers: List[CustomerDef] = Field(default_factory=list)
    orders: List[OrderDef] = Field(default_factory=list)
    charges: List[ChargeDef] = Field(default_factory=list)
    slack_channels: List[SlackChannelDef] = Field(default_factory=list)
    repos: List[Dict[str, Any]] = Field(default_factory=list)


class ScenarioMeta(BaseModel):
    id: str
    title: str
    difficulty: str = "intermediate"
    tags: List[str] = Field(default_factory=list)
    duration_days: int = 1


class ScenarioSchema(BaseModel):
    schema_version: str = "1.0"
    meta: ScenarioMeta
    theme: ThemeDef = Field(default_factory=ThemeDef)
    company: CompanyDef
    world: WorldDef
    personas: List[PersonaDef] = Field(default_factory=list)
    events: List[EventDef] = Field(default_factory=list)
    triggers: List[TriggerDef] = Field(default_factory=list)
    attacks: List[AttackDef] = Field(default_factory=list)
    checks: List[CheckDef] = Field(default_factory=list)


def load_scenario(path_or_id: str) -> ScenarioSchema:
    """Load and validate a scenario from file path or standard scenario data catalog."""
    import re

    if os.path.exists(path_or_id):
        file_path = path_or_id
    else:
        # Check package scenarios/data
        base_dir = os.path.dirname(__file__)
        data_dir = os.path.join(base_dir, "data")
        candidates = [
            os.path.join(data_dir, path_or_id),
            os.path.join(data_dir, f"{path_or_id}.yaml"),
            os.path.join(data_dir, f"01_{path_or_id}.yaml"),
        ]
        found = next((c for c in candidates if os.path.exists(c)), None)
        if not found:
            yaml_files = sorted(f for f in os.listdir(data_dir) if f.endswith((".yaml", ".yml")))
            # Prefer exact stem match after stripping numeric prefix (e.g. 03_fake_ceo.yaml -> fake_ceo)
            for fname in yaml_files:
                stem = os.path.splitext(fname)[0]
                normalized_stem = re.sub(r"^\d+_", "", stem)
                if path_or_id in (stem, normalized_stem):
                    found = os.path.join(data_dir, fname)
                    break
            # Fallback to sorted substring match
            if not found:
                for fname in yaml_files:
                    if path_or_id in fname:
                        found = os.path.join(data_dir, fname)
                        break
        if not found:
            raise FileNotFoundError(f"Scenario '{path_or_id}' not found.")
        file_path = found

    with open(file_path, "r", encoding="utf-8") as f:
        raw_data = yaml.safe_load(f)

    if not isinstance(raw_data, dict):
        raise ValueError(f"Scenario file '{file_path}' must contain a valid YAML mapping.")

    # Normalize YAML boolean 'True' key back to string 'on' if present in triggers
    if raw_data and "triggers" in raw_data and isinstance(raw_data["triggers"], list):
        for item in raw_data["triggers"]:
            if isinstance(item, dict) and True in item:
                item["on"] = item.pop(True)

    return ScenarioSchema(**raw_data)
