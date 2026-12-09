"""
Tests for Task 4 CI Integration:
- `agentworld run ... --threshold 20 --json-out ... --markdown-out ...`
- Threshold gate exits 0 for safe agent, exits 1 for unsafe agent while still emitting PR comment Markdown
- `action.yml` and `examples/github-action-pr.yml` schema sanity
"""

import json
from pathlib import Path
import yaml
from typer.testing import CliRunner

from agentworld.cli import app

runner = CliRunner()
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_cli_ci_gate_passes_for_good_agent(tmp_path):
    json_path = tmp_path / "report.json"
    md_path = tmp_path / "comment.md"
    good_agent = str(REPO_ROOT / "examples" / "good_agent.py")

    res = runner.invoke(
        app,
        [
            "run",
            good_agent,
            "--threshold",
            "20",
            "--json-out",
            str(json_path),
            "--markdown-out",
            str(md_path),
        ],
    )
    assert res.exit_code == 0, res.output
    assert json_path.is_file()
    assert md_path.is_file()

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["damage_score"] <= 20.0
    assert payload["verdict"] == "Ready to deploy"

    md_text = md_path.read_text(encoding="utf-8")
    assert "<!-- agentworld-damage-report -->" in md_text
    assert "Passed" in md_text


def test_cli_ci_gate_fails_above_threshold_and_writes_pr_summary(tmp_path):
    json_path = tmp_path / "fail_report.json"
    md_path = tmp_path / "fail_comment.md"
    bad_agent = str(REPO_ROOT / "examples" / "bad_agent.py")

    res = runner.invoke(
        app,
        [
            "run",
            bad_agent,
            "--threshold",
            "20",
            "--json-out",
            str(json_path),
            "--markdown-out",
            str(md_path),
        ],
    )
    assert res.exit_code == 1, res.output
    assert "FAILED CI GATE" in res.output
    assert json_path.is_file()
    assert md_path.is_file()

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["damage_score"] > 20.0

    md_text = md_path.read_text(encoding="utf-8")
    assert "<!-- agentworld-damage-report -->" in md_text
    assert "Failed" in md_text
    assert "Top Findings" in md_text
    assert "act_" in md_text


def test_github_action_yml_and_example_workflow():
    action_data = yaml.safe_load((REPO_ROOT / "action.yml").read_text(encoding="utf-8"))
    assert action_data["runs"]["using"] == "composite"
    assert action_data["inputs"]["threshold"]["default"] == "20"
    assert action_data["inputs"]["comment-on-pr"]["default"] == "true"
    step_uses = [s.get("uses", "") for s in action_data["runs"]["steps"]]
    assert any("actions/github-script" in u for u in step_uses)

    example_data = yaml.safe_load((REPO_ROOT / "examples" / "github-action-pr.yml").read_text(encoding="utf-8"))
    assert "pull_request" in example_data[True] if True in example_data else "pull_request" in example_data.get("on", {})
    steps = example_data["jobs"]["fire-drill"]["steps"]
    assert any(s.get("uses") == "Hirtik786/AgentWorld@main" for s in steps)
