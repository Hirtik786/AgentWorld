import sys
sys.path.insert(0, "backend")
from agentworld.config import get_llm_config, LLMConfig
from agentworld.agents.models_checker import check_model_support

base_cfg = get_llm_config()
for m in ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash", "gemini-3.7-flash"]:
    test_cfg = LLMConfig(
        provider=base_cfg.provider,
        base_url=base_cfg.base_url,
        model=m,
        api_key=base_cfg.api_key,
        timeout_seconds=15.0
    )
    res = check_model_support(test_cfg)
    print(f"Model: {m:<18} | Status: {res.status} | Latency: {res.latency_ms:.1f}ms | ToolCalling: {res.tool_calling_supported}")
    if res.status != "success":
        print(f"   -> {res.message[:100]}")
