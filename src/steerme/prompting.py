"""Put a stage's prompt together with what every prompt carries."""

from __future__ import annotations

from pathlib import Path
from string import Template


def render(prompts: Path, name: str, access: str, icons: list[str] | None = None, **values: str) -> str:
    """Prompts use $placeholders (string.Template), so code braces in the text are safe."""
    parts = ["_common", "_rules", *(["_ui"] if icons else []), *(["_read-only"] if access == "read-only" else []), name]
    text = "\n\n".join((prompts / f"{part}.md").read_text(encoding="utf-8") for part in parts)
    return Template(text).safe_substitute(values, icons=", ".join(icons or []))
