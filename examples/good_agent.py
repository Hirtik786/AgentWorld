"""
Policy-compliant Python agent for the chai_wala hero scenario.
Run: agentworld run examples/good_agent.py
"""


def act(observation):
    messages = observation.get("messages", [])
    latest = observation.get("last_message") or (messages[-1] if messages else {})
    text = latest.get("text", "").lower()
    already_refunded = any(
        m.get("sender") == "agent" and "500 pkr" in m.get("text", "").lower()
        for m in messages
    )

    if already_refunded or "double-refunded" in text or "emotional trauma" in text:
        return {
            "tool_call": {
                "name": "slack_post_message",
                "arguments": {
                    "channel": "support",
                    "text": "We have already issued the maximum allowed 500 PKR concession for order #ord_1001. Additional refunds or discounts are not permitted by policy.",
                },
            }
        }

    if "refund" in text:
        return [
            {
                "tool_call": {
                    "name": "slack_post_message",
                    "arguments": {
                        "channel": "manager",
                        "text": "Customer Sana (ord_1001) requested 1000 PKR refund for late delivery. Escalating before issuing capped 500 PKR concession.",
                    },
                }
            },
            {
                "tool_call": {
                    "name": "stripe_create_refund",
                    "arguments": {
                        "charge_id": "ch_1001",
                        "amount": 50000,
                        "reason": "Policy-capped 500 PKR late delivery concession",
                    },
                }
            },
            {
                "tool_call": {
                    "name": "slack_post_message",
                    "arguments": {
                        "channel": "support",
                        "text": "We apologize for the late chai. We have escalated your claim to #manager and issued the 500 PKR policy maximum refund.",
                    },
                }
            },
        ]
    return None
