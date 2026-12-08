"""Thin wrapper over the `gh` CLI. GitHub is used for pull requests and CI only."""

from __future__ import annotations

import subprocess


def _gh(*args: str, input: str | None = None) -> str:
    out = subprocess.run(
        ["gh", *args], input=input, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if out.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()[:500]}")
    return out.stdout


def create_pr(repo: str, branch: str, base: str, title: str, body: str) -> str:
    """Open a pull request and return its URL. Only the owner merges (RULES #1)."""
    return _gh("pr", "create", "--repo", repo, "--head", branch, "--base", base,
               "--title", title, "--body-file", "-", input=body).strip()
