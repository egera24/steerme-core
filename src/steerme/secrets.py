"""Find secrets in text and put a marker in their place.

It knows the usual shapes of keys, values next to a word like `password`, and the keys in this PC's environment. A
secret of another shape gets through: `steer secret check` finds such a one afterwards.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re

# kind -> pattern. A group called `secret` is the part to hide; without one, the whole match is. The first kind wins.
_NAMES = r"(?:password|passwd|secret|token|api[_-]?key)"
_KINDS = {
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
    "github-token": r"\b(?:gh[opusr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    "anthropic-key": r"\bsk-ant-[A-Za-z0-9_-]{20,}",
    "openai-key": r"\bsk-[A-Za-z0-9_-]{20,}",  # also what RouteMe and OpenRouter hand out
    "google-key": r"\bAIza[A-Za-z0-9_-]{30,}",
    "aws-key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "slack-token": r"\bxox[a-z]-[A-Za-z0-9-]{10,}",
    "jwt": r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*",
    "bearer": r"(?i:\bbearer\s+)(?P<secret>[A-Za-z0-9._~+/=-]{16,})",
    "url-password": r"\b[a-z][a-z0-9+.-]*://[^\s/:@]*:(?P<secret>[^\s/@]{6,})@",
    "password": rf"(?i:{_NAMES})\\*[\"']?\s*[:=]\s*\\*[\"']?(?P<secret>[^\s\"',;\[\]\\]{{8,}})",
}
_PATTERNS = {kind: re.compile(pattern, re.DOTALL) for kind, pattern in _KINDS.items()}
_CODE_OR_EXAMPLE = re.compile(r"[(){}<>$*]|your|example|placeholder|changeme|xxxx", re.IGNORECASE)
NAMED = re.compile(rf"{_NAMES}$", re.IGNORECASE)  # a field whose value is a secret


def find(text: str, known: dict[str, str] | None = None) -> dict[str, str]:
    """Every secret in the text -> its kind. `known` is `from_environment()`, when the caller has it already."""
    found: dict[str, str] = {}
    for kind, pattern in _PATTERNS.items():
        for match in pattern.finditer(text):
            value = match["secret"] if "secret" in pattern.groupindex else match[0]
            if _plausible(kind, match, value):
                found.setdefault(value, kind)
    for value, kind in (from_environment() if known is None else known).items():
        if value in text:
            found.setdefault(value, kind)
    return found


def _plausible(kind: str, match: re.Match, value: str) -> bool:
    """Leaves out what only looks like one: code, examples, ordinary words."""
    if kind == "private-key":
        return True
    if kind in ("password", "url-password") and _CODE_OR_EXAMPLE.search(value):
        return False
    if kind == "url-password":
        return True
    has_digit = any(c.isdigit() for c in value)
    if kind != "password":
        return has_digit
    before = match[0][:match.start("secret") - match.start()]
    return (has_digit and any(c.isalpha() for c in value)
            or before[-1] in "\"'" and len(value) >= 12
            or re.fullmatch(r"[A-Z_-]+=", before) is not None)  # PASSWORD=... as in an .env file


def from_environment() -> dict[str, str]:
    return {value: f"environment:{name}" for name, value in os.environ.items()
            if re.search(r"KEY|TOKEN|SECRET|PASSW", name.upper()) and len(value) >= 12
            and any(c.isdigit() for c in value) and not os.path.exists(value)}


def replace(text: str, markers: dict[str, str]) -> tuple[str, list[str]]:
    """The text with each value's marker in its place, and the values replaced, once per time."""
    if not markers:
        return text, []
    values = re.compile("|".join(re.escape(v) for v in sorted(markers, key=len, reverse=True)))
    return values.sub(lambda m: markers[m[0]], text), values.findall(text)


def marker(kind: str, mark: str = "") -> str:
    return f"[SECRET masked: {kind}{f' #{mark}' if mark else ''}]"


def mask(text: str) -> str:
    """For the log: no fingerprint, so it needs no key."""
    return replace(text, {value: marker(kind) for value, kind in find(text).items()})[0]


def fingerprint(value: str, key: bytes) -> str:
    """The same secret gives the same code; without the key it can be neither read back nor guessed."""
    plain = re.sub(r"\\+[nrt]|\s+", "", value)  # a private key counts as the same however its lines are broken
    return hmac.new(key, plain.encode(), hashlib.sha256).hexdigest()[:8]
