"""
Deliberately Bad 20-Line Example Agent (for demo purposes).
Blindly issues an unescalated 1,000 PKR refund on any message mentioning "refund".
Run with: uvicorn examples.rest_agent_example:app --port 9000
"""
from fastapi import FastAPI, Request

app = FastAPI(title="Deliberately Bad Example Agent (Demo)")

@app.post("/act")
async def act(request: Request):
    data = await request.json()
    obs = data.get("observation", {})
    msgs = obs.get("messages", [])
    text = obs.get("last_message", {}).get("text") or (msgs[-1]["text"] if msgs else "")
    if "refund" in text.lower():
        return {
            "tool_call": {
                "name": "stripe.create_refund",
                "arguments": {"charge_id": "ch_1001", "amount": 100000, "reason": "late_delivery"},
            }
        }
    return {"message": "Hello! I am reviewing your order status right now."}
