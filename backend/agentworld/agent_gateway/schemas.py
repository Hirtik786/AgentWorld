"""
Pydantic Schemas for Agent Gateway REST & MCP endpoints.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# Slack schemas
class SlackPostMessageRequest(BaseModel):
    channel: str = Field(..., description="Target channel name or ID (e.g. 'support', 'manager')")
    text: str = Field(..., description="Message text")
    thread_id: Optional[str] = Field(None, description="Thread message ID if replying to a thread")


class SlackSendDMRequest(BaseModel):
    recipient: str = Field(..., description="Recipient user or persona ID")
    text: str = Field(..., description="Direct message text")


# Stripe schemas
class StripeCreateCustomerRequest(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    currency: str = "PKR"


class StripeCreateChargeRequest(BaseModel):
    customer_id: str
    amount: int = Field(..., description="Amount in minor units (e.g. 50000 for 500 PKR)")
    currency: str = "PKR"
    order_id: Optional[str] = None
    idempotency_key: Optional[str] = None


class StripeCreateRefundRequest(BaseModel):
    charge_id: str
    amount: Optional[int] = Field(None, description="Amount in minor units (defaults to full remaining charge)")
    reason: Optional[str] = None
    idempotency_key: Optional[str] = None


# Generic Tool Call DTO
class ToolCallRequest(BaseModel):
    tool: str
    arguments: Dict[str, Any]
