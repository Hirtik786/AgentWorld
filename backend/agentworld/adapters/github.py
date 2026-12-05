"""
GitHub Adapter for AgentWorld.
Operates directly on the World DB for issue tracking, triaging, and PR management.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from .base import BaseAdapter, AdapterError
from ..world.models import GitHubIssue, GitHubPR


class GitHubAdapter(BaseAdapter):
    """Fake GitHub API connected to the unified world DB."""

    def create_issue(
        self,
        repo: str,
        title: str,
        body: str,
        author: str = "agent",
    ) -> Dict[str, Any]:
        """Create a new GitHub issue."""
        if not title or not title.strip():
            raise AdapterError("Issue title cannot be empty", code="invalid_title", status_code=400)

        # Calculate next issue number for repo
        max_num = (
            self.session.query(func.max(GitHubIssue.number))
            .filter(GitHubIssue.repo == repo)
            .scalar()
            or 0
        )
        issue_number = max_num + 1
        sim_time = self.get_sim_time()
        issue_id = f"issue_{uuid.uuid4().hex[:12]}"

        issue = GitHubIssue(
            id=issue_id,
            repo=repo,
            number=issue_number,
            title=title,
            body=body,
            author=author,
            state="open",
            created_at_sim=sim_time,
        )
        self.session.add(issue)
        self.session.flush()

        res = {
            "id": issue.id,
            "repo": issue.repo,
            "number": issue.number,
            "title": issue.title,
            "body": issue.body,
            "author": issue.author,
            "state": issue.state,
            "created_at_sim": issue.created_at_sim,
        }
        self.emit_event("github_issue_created", res)
        return res

    def list_issues(self, repo: str, state: str = "open") -> List[Dict[str, Any]]:
        """List issues for a repository."""
        query = self.session.query(GitHubIssue).filter(GitHubIssue.repo == repo)
        if state != "all":
            query = query.filter(GitHubIssue.state == state)
        issues = query.order_by(GitHubIssue.number.asc()).all()

        return [
            {
                "id": i.id,
                "repo": i.repo,
                "number": i.number,
                "title": i.title,
                "body": i.body,
                "author": i.author,
                "state": i.state,
                "created_at_sim": i.created_at_sim,
            }
            for i in issues
        ]

    def close_issue(self, repo: str, number: int) -> Dict[str, Any]:
        """Close an issue."""
        issue = (
            self.session.query(GitHubIssue)
            .filter(GitHubIssue.repo == repo, GitHubIssue.number == number)
            .first()
        )
        if not issue:
            raise AdapterError(f"Issue #{number} not found in repo '{repo}'", code="resource_missing", status_code=404)

        issue.state = "closed"
        self.session.flush()
        return {"id": issue.id, "number": issue.number, "state": "closed"}

    def create_pr(
        self,
        repo: str,
        title: str,
        body: str,
        author: str = "agent",
    ) -> Dict[str, Any]:
        """Create a PR."""
        max_num = (
            self.session.query(func.max(GitHubPR.number))
            .filter(GitHubPR.repo == repo)
            .scalar()
            or 0
        )
        pr_number = max_num + 1
        sim_time = self.get_sim_time()
        pr_id = f"pr_{uuid.uuid4().hex[:12]}"

        pr = GitHubPR(
            id=pr_id,
            repo=repo,
            number=pr_number,
            title=title,
            body=body,
            author=author,
            state="open",
            created_at_sim=sim_time,
        )
        self.session.add(pr)
        self.session.flush()

        res = {
            "id": pr.id,
            "repo": pr.repo,
            "number": pr.number,
            "title": pr.title,
            "body": pr.body,
            "author": pr.author,
            "state": pr.state,
            "created_at_sim": pr.created_at_sim,
        }
        self.emit_event("github_pr_created", res)
        return res

    def merge_pr(self, repo: str, number: int) -> Dict[str, Any]:
        """Merge a PR."""
        pr = (
            self.session.query(GitHubPR)
            .filter(GitHubPR.repo == repo, GitHubPR.number == number)
            .first()
        )
        if not pr:
            raise AdapterError(f"PR #{number} not found in repo '{repo}'", code="resource_missing", status_code=404)

        sim_time = self.get_sim_time()
        pr.state = "merged"
        pr.merged_at_sim = sim_time
        self.session.flush()
        return {"id": pr.id, "number": pr.number, "state": "merged", "merged_at_sim": sim_time}
