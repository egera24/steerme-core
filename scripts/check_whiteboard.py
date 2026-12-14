"""Check that the words on the whiteboard fit their boxes.

The whiteboard is a claude.ai artifact that only the owner can open, so an agent cannot look at it.
This script estimates, from the element data alone, whether each block's text fits inside the block
(the same counting rule the whiteboard type gives: about half the text size per letter, 1.35 times
the size per line). It is an estimate, so it errs on the safe side.

Input: a file with the board's elements, either a JSON list of elements, or the lines `db_list`
returns (one JSON object per line, the element under "data"). Usage:

    python scripts/check_whiteboard.py elements.json

Exit code 1 when something does not fit.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SIZES = {"small": 14, "body": 15, "large": 28, "title": 48, "huge": 96}
CHAR_WIDTH = 0.5  # of the text size, per letter
LINE_HEIGHT = 1.35  # of the text size, per line
PAD_X = 14  # inside a block, each side
PAD_Y = 10
ROOMY = {"rect", "rounded", "pill"}  # other kinds fit fewer words
ROOMY_FACTOR = 0.7
TOLERANCE = 6  # the estimate is cautious; a few units over is not an overflow


def _strip_marks(text: str) -> str:
    return re.sub(r"\*+|`", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text))


def wrapped_lines(text: str, width: float, size: float) -> int:
    """How many lines `text` takes when wrapped at `width`."""
    per_line = max(1, int(width / (size * CHAR_WIDTH)))
    total = 0
    for paragraph in _strip_marks(text).split("\n"):
        line_len, lines = 0, 1
        for word in paragraph.split():
            need = len(word) + (1 if line_len else 0)
            if line_len and line_len + need > per_line:
                lines += 1
                line_len = len(word)
            else:
                line_len += need
            while line_len > per_line:  # a single word longer than the line
                lines += 1
                line_len -= per_line
        total += lines
    return total


def check_element(el: dict) -> str | None:
    """Return a problem description, or None when the element fits (or is not checked)."""
    kind = el.get("type")
    text = el.get("text") or ""
    if not text:
        return None
    if kind == "shape" and el.get("w") and el.get("h"):
        size = SIZES.get(el.get("size", "body"), 15)
        factor = 1.0 if el.get("kind", "rounded") in ROOMY else ROOMY_FACTOR
        width = el["w"] * factor - 2 * PAD_X
        have = el["h"] * factor - 2 * PAD_Y
        need = wrapped_lines(text, width, size) * size * LINE_HEIGHT
        longest_word = max((len(w) for w in _strip_marks(text).split()), default=0)
        if longest_word * size * CHAR_WIDTH > width:
            return f"a word is wider than the box ({longest_word} letters, {int(width)} wide)"
        if need > have + TOLERANCE:
            return f"text needs about {int(need + 2 * PAD_Y)} high, box is {el['h']}"
    elif kind == "container" and el.get("w"):
        size = SIZES["body"]
        if len(_strip_marks(text)) * size * CHAR_WIDTH > el["w"]:
            return f"title is wider than its section ({el['w']})"
    return None


def load(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8").strip()
    if raw.startswith("["):
        return json.loads(raw)
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        obj = json.loads(line)
        data = obj.get("data", obj)
        data = {**data, "id": obj.get("id", data.get("id"))}
        out.append(data)
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    problems = []
    for el in load(Path(argv[1])):
        why = check_element(el)
        if why:
            snippet = _strip_marks(el.get("text", "")).replace("\n", " ")[:50]
            problems.append(f"{el.get('page', 'p1')} {el.get('id')}: {why}: {snippet}")
    report = "\n".join(problems) if problems else "all text fits"
    sys.stdout.buffer.write((report + "\n").encode("utf-8", errors="replace"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
