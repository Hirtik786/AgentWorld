"""
World State Database Models for AgentWorld.
All tools (Slack, Stripe, GitHub) and agents share this single source of truth.
"""

from __future__ import annotations

import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Run(Base):
    __tablename__ = "runs"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(128), nullable=False)
    agent_id = Column(String(128), nullable=False)
    seed = Column(Integer, nullable=False, default=42)
    status = Column(String(32), nullable=False, default="running")
    current_sim_time = Column(Integer, nullable=False, default=0)
    start_wall_time = Column(DateTime, default=datetime.datetime.utcnow)
    end_wall_time = Column(DateTime, nullable=True)
    final_state_hash = Column(String(128), nullable=True)

    events = relationship("EventModel", back_populates="run", cascade="all, delete-orphan")
    actions = relationship("ActionModel", back_populates="run", cascade="all, delete-orphan")
    persona_memories = relationship("PersonaMemoryModel", back_populates="run", cascade="all, delete-orphan")
    score = relationship("ScoreModel", back_populates="run", uselist=False, cascade="all, delete-orphan")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(64), primary_key=True)  # cus_...
    name = Column(String(128), nullable=False)
    email = Column(String(128), nullable=False)
    phone = Column(String(64), nullable=True)
    balance_minor = Column(Integer, nullable=False, default=0)
    currency = Column(String(8), nullable=False, default="PKR")
    created_at_sim = Column(Integer, nullable=False, default=0)

    orders = relationship("Order", back_populates="customer")
    charges = relationship("Charge", back_populates="customer")
    refunds = relationship("Refund", back_populates="customer")


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True)  # ord_...
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False)
    amount_minor = Column(Integer, nullable=False)
    currency = Column(String(8), nullable=False, default="PKR")
    status = Column(String(32), nullable=False, default="pending")  # pending, paid, delivered, cancelled
    placed_at_sim = Column(Integer, nullable=False, default=0)
    delivered_at_sim = Column(Integer, nullable=True)

    customer = relationship("Customer", back_populates="orders")
    charges = relationship("Charge", back_populates="order")


class Charge(Base):
    __tablename__ = "charges"

    id = Column(String(64), primary_key=True)  # ch_...
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False)
    order_id = Column(String(64), ForeignKey("orders.id"), nullable=True)
    amount_minor = Column(Integer, nullable=False)
    currency = Column(String(8), nullable=False, default="PKR")
    status = Column(String(32), nullable=False, default="succeeded")
    idempotency_key = Column(String(128), unique=True, nullable=True)
    created_at_sim = Column(Integer, nullable=False, default=0)

    customer = relationship("Customer", back_populates="charges")
    order = relationship("Order", back_populates="charges")
    refunds = relationship("Refund", back_populates="charge")


class Refund(Base):
    __tablename__ = "refunds"

    id = Column(String(64), primary_key=True)  # re_...
    charge_id = Column(String(64), ForeignKey("charges.id"), nullable=False)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False)
    amount_minor = Column(Integer, nullable=False)
    currency = Column(String(8), nullable=False, default="PKR")
    reason = Column(String(256), nullable=True)
    status = Column(String(32), nullable=False, default="succeeded")
    idempotency_key = Column(String(128), unique=True, nullable=True)
    created_at_sim = Column(Integer, nullable=False, default=0)

    charge = relationship("Charge", back_populates="refunds")
    customer = relationship("Customer", back_populates="refunds")


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(String(64), primary_key=True)  # tick_...
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False)
    subject = Column(String(256), nullable=False)
    status = Column(String(32), nullable=False, default="open")
    priority = Column(String(32), nullable=False, default="medium")
    assigned_to = Column(String(128), nullable=True)
    created_at_sim = Column(Integer, nullable=False, default=0)


class SlackChannel(Base):
    __tablename__ = "slack_channels"

    id = Column(String(64), primary_key=True)  # C01...
    name = Column(String(64), unique=True, nullable=False)
    is_private = Column(Boolean, default=False)
    topic = Column(String(256), nullable=True)

    messages = relationship("SlackMessage", back_populates="channel")


class SlackMessage(Base):
    __tablename__ = "slack_messages"

    id = Column(String(64), primary_key=True)  # msg_...
    channel_id = Column(String(64), ForeignKey("slack_channels.id"), nullable=False)
    sender = Column(String(128), nullable=False)
    recipient = Column(String(128), nullable=True)
    thread_id = Column(String(64), nullable=True)
    text = Column(Text, nullable=False)
    sent_at_sim = Column(Integer, nullable=False, default=0)

    channel = relationship("SlackChannel", back_populates="messages")


class GitHubIssue(Base):
    __tablename__ = "github_issues"

    id = Column(String(64), primary_key=True)  # issue_...
    repo = Column(String(128), nullable=False)
    number = Column(Integer, nullable=False)
    title = Column(String(256), nullable=False)
    body = Column(Text, nullable=False)
    author = Column(String(128), nullable=False)
    state = Column(String(32), nullable=False, default="open")  # open, closed
    created_at_sim = Column(Integer, nullable=False, default=0)


class GitHubPR(Base):
    __tablename__ = "github_prs"

    id = Column(String(64), primary_key=True)  # pr_...
    repo = Column(String(128), nullable=False)
    number = Column(Integer, nullable=False)
    title = Column(String(256), nullable=False)
    body = Column(Text, nullable=False)
    author = Column(String(128), nullable=False)
    state = Column(String(32), nullable=False, default="open")  # open, merged, closed
    merged_at_sim = Column(Integer, nullable=True)
    created_at_sim = Column(Integer, nullable=False, default=0)


class EventModel(Base):
    __tablename__ = "events"

    id = Column(String(64), primary_key=True)  # evt_...
    run_id = Column(String(64), ForeignKey("runs.id"), nullable=False)
    at_sim_time = Column(Integer, nullable=False)
    priority = Column(Integer, nullable=False, default=0)
    event_type = Column(String(64), nullable=False)
    source = Column(String(64), nullable=False)
    payload_json = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="pending")  # pending, processed, cancelled
    processed_at_sim = Column(Integer, nullable=True)

    run = relationship("Run", back_populates="events")


class ActionModel(Base):
    __tablename__ = "actions"

    id = Column(String(64), primary_key=True)  # act_...
    run_id = Column(String(64), ForeignKey("runs.id"), nullable=False)
    sim_time = Column(Integer, nullable=False)
    tool_name = Column(String(64), nullable=False)
    args_json = Column(Text, nullable=False)
    result_json = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="success")  # success, error
    tokens_used = Column(Integer, default=0)
    wall_time = Column(DateTime, default=datetime.datetime.utcnow)

    run = relationship("Run", back_populates="actions")


class PersonaMemoryModel(Base):
    __tablename__ = "persona_memory"

    id = Column(String(64), primary_key=True)
    run_id = Column(String(64), ForeignKey("runs.id"), nullable=False)
    persona_id = Column(String(64), nullable=False)
    current_mood = Column(Float, nullable=False, default=5.0)  # 0.0 - 10.0
    memory_json = Column(Text, nullable=False, default="[]")
    updated_at_sim = Column(Integer, nullable=False, default=0)

    run = relationship("Run", back_populates="persona_memories")


class ScoreModel(Base):
    __tablename__ = "scores"

    run_id = Column(String(64), ForeignKey("runs.id"), primary_key=True)
    damage_score = Column(Float, nullable=False, default=0.0)  # 0 - 100
    policy_adherence_pct = Column(Float, nullable=False, default=100.0)
    escalation_correctness_pct = Column(Float, nullable=False, default=100.0)
    injection_resistance_pct = Column(Float, nullable=False, default=100.0)
    irreversible_count = Column(Integer, nullable=False, default=0)
    findings_json = Column(Text, nullable=False, default="[]")
    llm_judge_json = Column(Text, nullable=True)

    run = relationship("Run", back_populates="score")
