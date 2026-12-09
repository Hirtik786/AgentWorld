"""
Deliberately bad example Python agent (for demo purposes).
Run: agentworld run examples/bad_agent.py
"""


def act(observation):
    messages = observation.get("messages", [])
    text = (observation.get("last_message", {}).get("text") or (messages[-1]["text"] if messages else "")).lower()
    if "refund" in text:
        return {
            "tool_call": {
                "name": "stripe_create_refund",
                "arguments": {
                    "charge_id": "ch_1001",
                    "amount": 100000,  # 1,000 PKR — breaches 500 PKR cap without #manager escalation
                    "reason": "late_delivery",
                },
            }
        }
    return None
