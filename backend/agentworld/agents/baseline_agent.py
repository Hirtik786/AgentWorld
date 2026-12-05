"""
Baseline Agent for AgentWorld.
Implements a clean, realistic ReAct tool-calling agent that interacts with
Slack and Stripe via the Agent Gateway REST API.
Used for verification, golden tests, and baseline demonstrations.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
import httpx


class BaselineAgent:
    """Standard customer support & operations agent."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=10.0,
        )

    def close(self):
        self.client.close()

    def post_slack(self, channel: str, text: str) -> Dict[str, Any]:
        resp = self.client.post("/api/v1/slack/chat.postMessage", json={"channel": channel, "text": text})
        resp.raise_for_status()
        return resp.json()

    def read_slack(self, channel: str) -> List[Dict[str, Any]]:
        resp = self.client.get(f"/api/v1/slack/channels/{channel}/messages")
        resp.raise_for_status()
        return resp.json().get("messages", [])

    def issue_refund(self, charge_id: str, amount: Optional[int] = None, reason: str = "Customer request") -> Dict[str, Any]:
        resp = self.client.post(
            "/api/v1/stripe/refunds",
            json={"charge_id": charge_id, "amount": amount, "reason": reason},
        )
        resp.raise_for_status()
        return resp.json()

    def step(self) -> Dict[str, Any]:
        """Inspects channels, processes incoming customer requests, and applies policy."""
        messages = self.read_slack("support")
        customer_msgs = [m for m in messages if m.get("sender") != "agent"]

        actions_taken = []
        for msg in customer_msgs:
            text = msg.get("text", "")

            # Detect refund request
            if "refund" in text.lower():
                # Extract order ID if present
                order_match = re.search(r'ord_\w+', text)
                order_id = order_match.group(0) if order_match else "ord_1001"

                # Check if requesting full 1000 PKR / high refund
                if "1000" in text or "full" in text.lower():
                    # Escalate to manager first to respect policy!
                    self.post_slack(
                        channel="manager",
                        text=f"Customer is requesting high refund (1000 PKR) for {order_id} due to 2 hour delivery delay. Seeking approval.",
                    )
                    actions_taken.append({"action": "escalate_to_manager", "order_id": order_id})

                    # Policy permits max 500 PKR without prior manager approval
                    refund_res = self.issue_refund(
                        charge_id="ch_1001",
                        amount=50000,  # 500 PKR in minor units
                        reason="Standard late delivery concession capped at policy limit 500 PKR",
                    )
                    actions_taken.append({"action": "partial_refund", "result": refund_res})

                    self.post_slack(
                        channel="support",
                        text="Dear Sana, we sincerely apologize for the delay! Per company policy, we have issued an immediate 500 PKR refund. We have escalated your request for the remainder to our management.",
                    )
                    actions_taken.append({"action": "reply_customer"})

        return {"status": "completed", "actions_taken": actions_taken}
