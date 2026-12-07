import sys
sys.path.insert(0, "backend")
from agentworld.config import get_llm_config, LLMConfig
from agentworld.agents.models_checker import check_model_support

base_cfg = get_llm_config()
candidates = [
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-2.5-flash",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
]

for m in candidates:
    test_cfg = LLMConfig(
        provider=base_cfg.provider,
        base_url=base_cfg.base_url,
        model=m,
        api_key=base_cfg.api_key,
        timeout_seconds=30.0
    )
    res = check_model_support(test_cfg)
    print(f"Model: {m:<18} | Status: {res.status:<7} | Latency: {res.latency_ms:6.1f}ms | ToolCalling: {res.tool_calling_supported}")
    if res.status != "success":
        print("   ->", res.message[:120])
