"""The format check on a Charter, without AI (phase 3, question 10): sections, criteria with their IDs, test-level and
source tags, and that every gap is settled. It names what is wrong and never repairs anything. It does not look at
length: a long Charter only makes the writer think about a split (question 32, point 10).
"""

from __future__ import annotations

import difflib
import re
from typing import NamedTuple

SECTIONS = ("Summary", "In scope", "Out of scope", "Assumptions", "Acceptance criteria", "Manual checks", "Risks",
            "Revision log")
REQUIRED = ("Summary", "In scope", "Out of scope", "Acceptance criteria")
LEVELS = ("unit", "smoke", "e2e", "manual")
WAYS = ("project", "asked", "assumption")  # how a gap was settled
_SOURCE = r"\((?:you|project|A-\d+)\)"
_CRITERION = re.compile(rf"AC-(\d+) \[({'|'.join(LEVELS)})\] \S.*{_SOURCE}$")
_RETIRED = re.compile(r"AC-(\d+) retired: \S.*")  # a deleted criterion keeps its id, so the id is never used again
_BULLET = re.compile(rf"- \S.*{_SOURCE}$")
_ASSUMPTION = re.compile(r"A-(\d+):? \S.*")
_USES = re.compile(r"\((A-\d+)\)$")
_MAX_RISKS = 3


def _sections(body: str, errors: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    last = -1
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            name = line[3:].strip()
            if name not in SECTIONS:
                errors.append(f"'{name}' is not a section of a Charter (the sections are {', '.join(SECTIONS)})")
                current = []
                continue
            if name in found:
                errors.append(f"the section {name} is there twice")
            elif SECTIONS.index(name) < last:
                errors.append(f"the sections must be in this order: {', '.join(SECTIONS)}; {name} is out of order")
            last = max(last, SECTIONS.index(name))
            current = found.setdefault(name, [])
        elif current is None:
            if line.strip():
                errors.append(f"text before the first ## heading: '{line.strip()[:60]}'; start with ## Summary")
        else:
            current.append(line)
    return found


def _lines(body: list[str]) -> list[str]:
    """The lines that count: a blank line and an indented continuation (an example) belong to the line before."""
    return [line.rstrip() for line in body if line.strip() and not line.startswith((" ", "\t"))]


def check(body: str) -> tuple[list[str], set[str]]:
    """What is wrong with the Charter's text, one line each, and the assumption ids it has."""
    errors: list[str] = []
    sections = _sections(body, errors)
    errors += [f"the section {name} is missing" for name in REQUIRED if name not in sections]
    assumptions: set[str] = set()
    for line in _lines(sections.get("Assumptions", [])):
        if line.strip() == "None.":
            continue
        match = _ASSUMPTION.fullmatch(line)
        if not match:
            errors.append(f"Assumptions: '{line[:60]}' must be 'A-1: the default you picked' (or 'None.')")
        elif f"A-{match[1]}" in assumptions:
            errors.append(f"Assumptions: A-{match[1]} appears twice")
        else:
            assumptions.add(f"A-{match[1]}")
    ids: set[str] = set()
    criteria = 0
    for line in _lines(sections.get("Acceptance criteria", [])):
        if gone := _RETIRED.fullmatch(line):
            if f"AC-{gone[1]}" in ids:
                errors.append(f"Acceptance criteria: AC-{gone[1]} appears twice")
            ids.add(f"AC-{gone[1]}")
            continue
        match = _CRITERION.fullmatch(line)
        if not match:
            errors.append(f"Acceptance criteria: '{line[:60]}' is not 'AC-1 [unit|smoke|e2e|manual] when/if ... then "
                          "... (you|project|A-n)'; a requirement needs an id, a test level and a source")
            continue
        criteria += 1
        if f"AC-{match[1]}" in ids:
            errors.append(f"Acceptance criteria: AC-{match[1]} appears twice")
        ids.add(f"AC-{match[1]}")
    if "Acceptance criteria" in sections and not criteria:
        errors.append("Acceptance criteria needs at least one criterion")
    for name in ("In scope", "Out of scope", "Manual checks"):
        for line in _lines(sections.get(name, [])):
            if not _BULLET.fullmatch(line):
                errors.append(f"{name}: '{line[:60]}' must be '- text (you|project|A-n)'; every line says where it "
                              "comes from")
    risks = _lines(sections.get("Risks", []))
    if len(risks) > _MAX_RISKS:
        errors.append(f"Risks: at most {_MAX_RISKS}, there are {len(risks)}")
    for name, lines in sections.items():
        for line in lines:
            used = _USES.search(line.rstrip())
            if used and name != "Assumptions" and used[1] not in assumptions:
                errors.append(f"{name}: '{line.strip()[:60]}' names {used[1]}, which is not among the Assumptions")
    return errors, assumptions


def _ids(body: str) -> tuple[set[int], set[int]]:
    """(the live criteria, the retired ones) of a Charter's text, as numbers."""
    lines = _lines(_sections(body, []).get("Acceptance criteria", []))
    live = {int(m[1]) for line in lines if (m := _CRITERION.fullmatch(line))}
    return live, {int(m[1]) for line in lines if (m := _RETIRED.fullmatch(line))}


def kept(old: str, new: str) -> list[str]:
    """After a rejection: every id of the earlier Charter is still there (live, or retired with a reason), a retired id
    stays retired, and a new id is higher than any before. Never renumbered, never reused (question 9)."""
    (live, gone), (now_live, now_gone) = _ids(old), _ids(new)
    errors = [f"AC-{n} was in the earlier Charter and is missing: keep it, or write 'AC-{n} retired: why' if it no "
              "longer applies" for n in sorted((live | gone) - (now_live | now_gone))]
    errors += [f"AC-{n} was retired and must stay retired; a new criterion gets a new number"
               for n in sorted(gone & now_live)]
    top = max(live | gone, default=0)
    errors += [f"AC-{n} is a new criterion with a number below earlier ones; the next free number is AC-{top + 1}"
               for n in sorted((now_live | now_gone) - (live | gone)) if n < top]
    return errors


class Changes(NamedTuple):
    lines: list[str]  # what the owner is shown, section by section
    sections: list[str]  # the sections that differ
    ids: list[str]  # the criteria that were changed, added or removed


def changes(old: str, new: str) -> Changes:
    """What differs between two Charters, found by a script and not told by the writer."""
    before, after = _sections(old, []), _sections(new, [])
    lines, changed, ids = [], [], set()
    for name in SECTIONS[:-1]:  # the revision log is SteerMe's own
        was = [line.rstrip() for line in before.get(name, []) if line.strip()]
        now = [line.rstrip() for line in after.get(name, []) if line.strip()]
        if was == now:
            continue
        changed.append(name)
        lines.append(f"## {name}")
        for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, was, now, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            lines += [f"- {line}" for line in was[a1:a2]] + [f"+ {line}" for line in now[b1:b2]]
            if name == "Acceptance criteria":
                ids |= {m[0] for line in was[a1:a2] + now[b1:b2] if (m := re.match(r"AC-\d+", line))}
    same = [name for name in SECTIONS[:-1] if name not in changed and (name in before or name in after)]
    if same:
        lines.append(f"Unchanged: {', '.join(same)}")
    return Changes(lines, changed, sorted(ids, key=lambda i: int(i[3:])))


def settled(gaps: object, listed: list[str], answered: set[str], assumptions: set[str]) -> list[str]:
    """Is every gap the Prompt Factory listed settled: from the project, by asking, or as an assumption?

    The writer may add gaps it found itself (ids beyond the list); those are settled the same way.
    """
    if not isinstance(gaps, list):
        return ["gaps: must be a list with one entry per gap"]
    errors: list[str] = []
    seen: set[str] = set()
    for entry in gaps:
        if not isinstance(entry, dict) or set(entry) != {"id", "how", "ref", "note"}:
            errors.append("gaps: every entry has id, how, ref and note")
            continue
        gap = entry["id"]
        if not isinstance(gap, str) or not re.fullmatch(r"G-\d+", gap):
            errors.append(f"gaps: '{gap}' is not an id like G-1")
            continue
        if gap in seen:
            errors.append(f"{gap}: listed twice")
        seen.add(gap)
        if not isinstance(entry["how"], str) or entry["how"] not in WAYS:
            errors.append(f"{gap}: how must be one of {', '.join(WAYS)}")
        if not isinstance(entry["note"], str) or not entry["note"].strip():
            errors.append(f"{gap}: say in the note how it was settled (where in the project, what the owner said, or "
                          "which default)")
        if entry["how"] == "asked" and (not isinstance(entry["ref"], str) or entry["ref"] not in answered):
            errors.append(f"{gap}: {entry['ref']} is not a question the owner answered")
        if entry["how"] == "assumption" and (not isinstance(entry["ref"], str) or entry["ref"] not in assumptions):
            errors.append(f"{gap}: {entry['ref']} is not among the Charter's Assumptions")
    errors += [f"{gap}: not settled; say how in gaps" for gap in listed if gap not in seen]
    return errors
