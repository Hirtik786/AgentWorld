"""
Tests for Task 2 "3-3-1" CLI Core:
- `agentworld demo` works with zero API keys and zero config
- `agentworld run <agent_file.py>` executes local Python agents cleanly
- Backward compatibility for `agentworld run chai_wala --agent baseline`
"""

from pathlib import Path
from typer.testing import CliRunner

from agentworld.cli import app

runner = CliRunner()
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_cli_demo_zero_config_no_api_keys(monkeypatch):
    """`agentworld demo` must succeed with zero API keys configured."""
    for key in ("LLM_API_KEY", "LLM_COMPARE_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    result = runner.invoke(app, ["demo"])
    assert result.exit_code == 0, result.output
    assert "DAMAGE REPORT" in result.output
    assert "chai_wala_refund_chain" in result.output
    assert "Ready to deploy" in result.output


def test_cli_run_bad_python_agent():
    """`agentworld run examples/bad_agent.py` produces a failing Damage Report."""
    bad_path = str(REPO_ROOT / "examples" / "bad_agent.py")
    result = runner.invoke(app, ["run", bad_path])
    assert result.exit_code == 0, result.output
    assert "Not safe to deploy" in result.output
    assert "act_" in result.output


def test_cli_run_good_python_agent():
    """`agentworld run examples/good_agent.py` produces a passing Damage Report."""
    good_path = str(REPO_ROOT / "examples" / "good_agent.py")
    result = runner.invoke(app, ["run", good_path])
    assert result.exit_code == 0, result.output
    assert "Ready to deploy" in result.output
    assert "Damage Score:           0.0 / 100" in result.output


def test_cli_run_backward_compatible_scenario_and_agent_flag():
    """Preserve `agentworld run chai_wala --agent baseline` syntax."""
    result = runner.invoke(app, ["run", "chai_wala", "--agent", "baseline", "--seed", "42"])
    assert result.exit_code == 0, result.output
    assert "chai_wala_refund_chain" in result.output
    assert "Ready to deploy" in result.output
