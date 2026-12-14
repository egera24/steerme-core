"""Put a stage's prompt together with what every prompt carries."""

from __future__ import annotations

import re
from pathlib import Path
from string import Template


def render(prompts: Path, name: str, access: str, icons: list[str] | None = None, rules: bool = True,
           **values: str) -> str:
    """Prompts use $placeholders (string.Template), so code braces in the text are safe.

    `rules=False` leaves out the coding rules, for a step that writes no code (the Prompt Factory).
    """
    parts = ["_common", *(["_rules"] if rules else []), *(["_ui"] if icons else []),
             *(["_read-only"] if access == "read-only" else []), name]
    text = "\n\n".join((prompts / f"{part}.md").read_text(encoding="utf-8") for part in parts)
    return Template(text).safe_substitute(values, icons=", ".join(icons or []))


def template_version(prompts: Path, name: str) -> str:
    """The version in the first line of a prompt file: `<!-- template: 1 -->`. It goes in every call's record."""
    text = (prompts / f"{name}.md").read_text(encoding="utf-8")
    return re.search(r"<!--\s*template:\s*(\S+)\s*-->", text)[1]
