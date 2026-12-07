import sys
sys.path.insert(0, "backend")
import urllib.request
import json
from agentworld.config import get_llm_config

cfg = get_llm_config()
url = f"{cfg.base_url.rstrip('/')}/models"
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {cfg.api_key}"})
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read())
        print("AVAILABLE MODELS IN GOOGLE OPENAI ENDPOINT:")
        models = [m.get("id") for m in data.get("data", [])]
        for m in sorted(models):
            print(" -", m)
except Exception as e:
    print("Error listing models:", e)
