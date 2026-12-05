"""Translate one upstream version into each distribution's version syntax.

Upstream versions may carry a pre-release suffix: 1.2.0-rc1, 1.2.0~rc1, 1.2.0rc1,
1.2.0-beta.2, 1.2.0-alpha. A pre-release must sort BEFORE the release in every scheme.
Post-release suffixes are not handled and are rejected.
"""

from __future__ import annotations

import re

_PRE = re.compile(r"^(?P<base>[0-9]+(?:\.[0-9]+)*)(?:[-~_.]?(?P<tag>alpha|beta|rc|pre|a|b)\.?(?P<n>[0-9]*))?$")
_CANON = {"a": "alpha", "b": "beta", "pre": "pre"}


class VersionTranslateError(ValueError):
    pass


def parse(version: str) -> tuple[str, str, str]:
    """Return (base, tag, number). tag is '' for a final release."""
    m = _PRE.match(version)
    if not m:
        raise VersionTranslateError(
            f"cannot translate version {version!r}: use digits and dots, optionally followed by alpha, beta or rc and a number"
        )
    tag = m.group("tag") or ""
    return m.group("base"), _CANON.get(tag, tag), m.group("n") or ""


def deb(version: str) -> str:
    base, tag, n = parse(version)
    return base + (f"~{tag}{n}" if tag else "")


def rpm(version: str, release: int) -> tuple[str, str]:
    """Return (Version, Release). Pre-releases use a 0.N release so they sort first."""
    base, tag, n = parse(version)
    if tag:
        return base, f"0.{release}.{tag}{n}"
    return base, str(release)


def arch(version: str) -> str:
    base, tag, n = parse(version)
    # pacman vercmp 7.1.0 orders 1.2.0rc1 before 1.2.0, so the tag is appended directly.
    return base + (f"{tag}{n}" if tag else "")


def gentoo(version: str) -> str:
    base, tag, n = parse(version)
    suffix = {"alpha": "_alpha", "beta": "_beta", "rc": "_rc", "pre": "_pre"}.get(tag, "")
    return base + (f"{suffix}{n}" if tag else "")


def alpine(version: str) -> str:
    return gentoo(version)  # apk uses the same _alpha _beta _rc _pre suffix syntax


def nix(version: str) -> str:
    base, tag, n = parse(version)
    return base + (f"-{tag}{n}" if tag else "")


def void(version: str) -> str:
    base, tag, n = parse(version)
    return base + (f"_{tag}{n}" if tag else "")  # xbps version: ordering handled by revision rules


def homebrew(version: str) -> str:
    base, tag, n = parse(version)
    return base + (f"-{tag}{n}" if tag else "")
