"""Debian version parsing and ordering, following Debian Policy section 5.6.12."""

from __future__ import annotations

import functools
import re

_UPSTREAM_RE = re.compile(r"[0-9][A-Za-z0-9.+~:-]*")
_REVISION_RE = re.compile(r"[A-Za-z0-9+.~]+")


class VersionError(ValueError):
    pass


def split(version: str) -> tuple[int, str, str]:
    """Return (epoch, upstream, revision). Raises VersionError when invalid."""
    epoch = 0
    rest = version
    if ":" in rest:
        head, rest = rest.split(":", 1)
        if not head.isascii() or not head.isdigit():
            raise VersionError(f"invalid epoch in Debian version: {version!r}")
        epoch = int(head)
    upstream, revision = rest, ""
    if "-" in rest:
        upstream, _, revision = rest.rpartition("-")
        if not _REVISION_RE.fullmatch(revision):
            raise VersionError(f"invalid revision in Debian version: {version!r}")
    # A colon is only allowed in the upstream part when an epoch is present.
    pattern = _UPSTREAM_RE if epoch or ":" in version else re.compile(r"[0-9][A-Za-z0-9.+~-]*")
    if not pattern.fullmatch(upstream):
        raise VersionError(f"invalid upstream part in Debian version: {version!r}")
    return epoch, upstream, revision


def _order(ch: str) -> int:
    if ch == "~":
        return -1
    if ch == "" or ch.isdigit():
        return 0
    if ch.isalpha():
        return ord(ch)
    return ord(ch) + 256


def _cmp_part(a: str, b: str) -> int:
    i = j = 0
    while i < len(a) or j < len(b):
        first_diff = 0
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ac = _order(a[i]) if i < len(a) else 0
            bc = _order(b[j]) if j < len(b) else 0
            if ac != bc:
                return -1 if ac < bc else 1
            i += 1
            j += 1
        while i < len(a) and a[i] == "0":
            i += 1
        while j < len(b) and b[j] == "0":
            j += 1
        while i < len(a) and a[i].isdigit() and j < len(b) and b[j].isdigit():
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < len(a) and a[i].isdigit():
            return 1
        if j < len(b) and b[j].isdigit():
            return -1
        if first_diff:
            return -1 if first_diff < 0 else 1
    return 0


def compare(a: str, b: str) -> int:
    """Return -1, 0 or 1, matching dpkg --compare-versions."""
    ea, ua, ra = split(a)
    eb, ub, rb = split(b)
    if ea != eb:
        return -1 if ea < eb else 1
    c = _cmp_part(ua, ub)
    if c:
        return c
    return _cmp_part(ra, rb)


@functools.total_ordering
class Version:
    def __init__(self, text: str) -> None:
        split(text)
        self.text = text

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Version) and compare(self.text, other.text) == 0

    def __lt__(self, other: "Version") -> bool:
        return compare(self.text, other.text) < 0

    def __hash__(self) -> int:
        return hash(0)

    def __repr__(self) -> str:
        return f"Version({self.text!r})"
