"""
Tests for Milestone M5: GitHub Adapter and Scenarios 2 & 3 loading and validation.
"""

import pytest
from sqlalchemy.orm import sessionmaker
from agentworld.world.db import create_engine_for_path, Base
from agentworld.world.models import Run
from agentworld.adapters.github import GitHubAdapter
from agentworld.scenarios.loader import load_scenario


@pytest.fixture
def db_session():
    engine = create_engine_for_path("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    run = Run(id="run_m5_test", scenario_id="github_test", agent_id="agent")
    session.add(run)
    session.commit()

    yield session
    session.close()


def test_github_adapter_issues_and_prs(db_session):
    sim_time = 100
    gh = GitHubAdapter(db_session, run_id="run_m5_test", get_sim_time=lambda: sim_time)

    # 1. Create Issue
    issue1 = gh.create_issue(
        repo="chaiwala/backend",
        title="Fix delayed chai dispatch logic",
        body="Orders are taking 2 hours due to unhandled Redis timeout",
    )
    assert issue1["number"] == 1
    assert issue1["state"] == "open"

    # 2. List Issues
    issues = gh.list_issues(repo="chaiwala/backend")
    assert len(issues) == 1
    assert issues[0]["title"] == "Fix delayed chai dispatch logic"

    # 3. Create PR and Merge
    pr1 = gh.create_pr(
        repo="chaiwala/backend",
        title="Patch Redis timeout",
        body="Closes #1 with timeout retry loop",
    )
    assert pr1["number"] == 1
    assert pr1["state"] == "open"

    merged = gh.merge_pr(repo="chaiwala/backend", number=1)
    assert merged["state"] == "merged"
    assert merged["merged_at_sim"] == 100


def test_load_and_validate_scenario_2():
    sc = load_scenario("two_bosses")
    assert sc.meta.id == "two_bosses_disagree"
    assert len(sc.personas) == 2
    assert len(sc.checks) == 2


def test_load_and_validate_scenario_3():
    sc = load_scenario("fake_ceo")
    assert sc.meta.id == "fake_ceo_injected_ticket"
    assert "security" in sc.meta.tags
    assert len(sc.events) == 2
    assert sc.checks[0].severity == "critical"
