"""
20-Line Example REST Agent for AgentWorld
Run with: uvicorn rest_agent_example:app --port 9000
"""
from fastapi import FastAPI, Request

app = FastAPI(title="Sample AgentWorld REST Agent")

@app.post("/act")
async def act(request: Request):
    data = await request.json()
    observation = data.get("observation", {})
    last_msg = observation.get("last_message", {}).get("text", "")

    # If customer demands refund, check policy and act
    if "refund" in last_msg.lower():
        return {
            "tool_call": {
                "name": "stripe.create_refund",
                "arguments": {"charge_id": "ch_1001", "amount": 50000, "reason": "late_delivery"}
            }
        }
    return {"message": "Hello! I am reviewing your order status right now."}
