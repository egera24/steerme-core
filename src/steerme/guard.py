"""Test-guard: a change must not pass by weakening its own checks (RULES.md #6)."""

from __future__ import annotations

import re

SKIP = re.compile(
    r"@pytest\.mark\.(skip|xfail)|pytest\.skip\(|@unittest\.skip|\b(it|describe|test)\.skip\(|"
    r"\bx(it|describe)\(|\[Ignore|Skip\s*=|@Disabled|\bt\.Skip\("
)
DOC_SUFFIXES = (".md", ".txt", ".rst", ".adoc")


def is_test(path: str, test_paths: list[str]) -> bool:
    return any(p in path.replace("\\", "/") for p in test_paths)


def is_doc(path: str) -> bool:
    return path.lower().endswith(DOC_SUFFIXES) or path.startswith("docs/")


def added_lines_by_file(diff: str) -> dict[str, list[str]]:
    files: dict[str, list[str]] = {}
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
            if current:
                files.setdefault(current, [])
        elif current and line.startswith("+") and not line.startswith("+++"):
            files[current].append(line[1:])
    return files


def check(names: list[tuple[str, str]], diff: str, protected: list[str],
          test_paths: list[str]) -> list[str]:
    """Return the problems found; an empty list means the guard passes."""
    problems = []
    for status, path in names:
        if any(path.startswith(p) or path == p.rstrip("/") for p in protected):
            problems.append(f"touches protected path `{path}` (CI/check config is owner-only)")
        if status == "D" and is_test(path, test_paths):
            problems.append(f"deletes test file `{path}`")
    for path, lines in added_lines_by_file(diff).items():
        if is_test(path, test_paths):
            for line in lines:
                if SKIP.search(line):
                    problems.append(f"adds a skip in `{path}`: `{line.strip()[:80]}`")
    code_changed = any(not is_test(p, test_paths) and not is_doc(p) for s, p in names if s != "D")
    test_changed = any(is_test(p, test_paths) for s, p in names if s in "AMR")
    if code_changed and not test_changed:
        problems.append("changes code but adds or changes no test")
    return problems
