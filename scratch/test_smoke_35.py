import sys
sys.path.insert(0, "backend")
sys.path.insert(0, ".")
from agentworld.config import get_llm_config
from scripts.run_real_benchmarks import run_smoke_test

# Temporarily test with gemini-3.5-flash
import os
os.environ["LLM_MODEL"] = "gemini-3.5-flash"
rep, runs = run_smoke_test()
print("SMOKE SUCCESSFUL!")
print("Run ID:", rep["run_id"])
print("Tokens In:", rep.get("execution_metrics", {}).get("tokens_in"))
print("Tokens Out:", rep.get("execution_metrics", {}).get("tokens_out"))
print("Latency (s):", rep.get("execution_metrics", {}).get("wall_time_sec"))
