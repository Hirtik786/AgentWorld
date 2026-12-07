import sys
sys.path.insert(0, "backend")
from agentworld.config import get_llm_config, LLMConfig
from agentworld.agents.models_checker import check_model_support

base_cfg = get_llm_config()
test_cfg = LLMConfig(
    provider=base_cfg.provider,
    base_url=base_cfg.base_url,
    model="gemini-3.8-flash",
    api_key=base_cfg.api_key,
    timeout_seconds=30.0
)
res = check_model_support(test_cfg)
print(f"gemini-3.8-flash -> Status: {res.status} | Latency: {res.latency_ms:.1f}ms | ToolCalling: {res.tool_calling_supported}")
if res.status != "success":
    print("Error:", res.message[:150])
