"""Thin wrapper over the `gh` CLI. GitHub labels are the task state; comments carry plans and reviews."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

MARK = "<!-- steer:"  # every comment the runner writes starts with this; anything else is the owner's


@dataclass
class Comment:
    body: str
    created_at: str

    @property
    def kind(self) -> str | None:
        """The steer marker kind (`plan`, `review`, ...) or None for an owner comment."""
        if not self.body.startswith(MARK):
            return None
        return self.body[len(MARK) :].split("-->", 1)[0].strip()


@dataclass
class Issue:
    repo: str
    number: int
    title: str
    body: str
    labels: set[str]
    comments: list[Comment] = field(default_factory=list)

    @property
    def state(self) -> str | None:
        steer = sorted(lb for lb in self.labels if lb.startswith("steer:"))
        return steer[0] if steer else None

    def last(self, kind: str) -> int:
        """Index of the last steer comment of this kind, or -1."""
        for i in range(len(self.comments) - 1, -1, -1):
            if self.comments[i].kind == kind:
                return i
        return -1

    def owner_comments_after(self, index: int) -> list[str]:
        return [c.body for c in self.comments[index + 1 :] if c.kind is None]


def _gh(*args: str, input: str | None = None) -> str:
    out = subprocess.run(
        ["gh", *args], input=input, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if out.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()[:500]}")
    return out.stdout


def _comments(raw: list[dict]) -> list[Comment]:
    return [Comment(c.get("body") or "", c.get("createdAt") or "") for c in raw]


class GitHub:
    """Everything the runner needs from GitHub. Tests replace this class with a fake."""

    def open_steer_issues(self, repo: str) -> list[tuple[int, str]]:
        data = json.loads(
            _gh("issue", "list", "--repo", repo, "--state", "open", "--limit", "200",
                "--json", "number,labels")
        )
        found = []
        for item in data:
            steer = sorted(lb["name"] for lb in item["labels"] if lb["name"].startswith("steer:"))
            if steer:
                found.append((item["number"], steer[0]))
        return found

    def issue(self, repo: str, number: int) -> Issue:
        d = json.loads(
            _gh("issue", "view", str(number), "--repo", repo,
                "--json", "number,title,body,labels,comments")
        )
        return Issue(repo, d["number"], d["title"], d.get("body") or "",
                     {lb["name"] for lb in d["labels"]}, _comments(d.get("comments", [])))

    def set_state(self, issue: Issue, state: str) -> None:
        old = [lb for lb in issue.labels if lb.startswith("steer:") and lb != state]
        args = ["issue", "edit", str(issue.number), "--repo", issue.repo, "--add-label", state]
        for lb in old:
            args += ["--remove-label", lb]
        _gh(*args)
        issue.labels = (issue.labels - set(old)) | {state}

    def comment(self, issue: Issue, kind: str, text: str) -> None:
        body = f"{MARK}{kind} -->\n{text}"
        _gh("issue", "comment", str(issue.number), "--repo", issue.repo, "--body-file", "-",
            input=body)
        issue.comments.append(Comment(body, ""))

    def pr(self, repo: str, branch: str) -> dict | None:
        """The PR for a branch: {url, state, comments} with PR comments and review bodies, or None."""
        try:
            d = json.loads(_gh("pr", "view", branch, "--repo", repo,
                               "--json", "url,state,comments,reviews"))
        except RuntimeError:
            return None
        texts = _comments(d.get("comments", [])) + _comments(
            [r for r in d.get("reviews", []) if r.get("body")]
        )
        texts.sort(key=lambda c: c.created_at)
        return {"url": d["url"], "state": d["state"], "comments": texts}

    def create_pr(self, repo: str, branch: str, base: str, title: str, body: str) -> str:
        return _gh("pr", "create", "--repo", repo, "--head", branch, "--base", base,
                   "--title", title, "--body-file", "-", input=body).strip()

    def pr_comment(self, repo: str, branch: str, kind: str, text: str) -> None:
        _gh("pr", "comment", branch, "--repo", repo, "--body-file", "-",
            input=f"{MARK}{kind} -->\n{text}")

    def ensure_labels(self, repo: str, labels: list[str]) -> None:
        for lb in labels:
            try:
                _gh("label", "create", lb, "--repo", repo, "--color", "5319e7", "--force")
            except RuntimeError:
                pass
