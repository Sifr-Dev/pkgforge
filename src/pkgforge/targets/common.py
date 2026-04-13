"""Helpers shared by the target renderers."""

from __future__ import annotations

import shlex
from dataclasses import dataclass

from ..manifest import Manifest
from .. import maps


@dataclass
class Rendered:
    files: dict[str, str]  # relative path -> text
    notes: list[str]  # warnings the user should read


def q(s: str) -> str:
    return shlex.quote(s)


def wrap(text: str, width: int = 78) -> list[str]:
    import textwrap

    out: list[str] = []
    for para in text.strip().split("\n\n"):
        out.extend(textwrap.wrap(" ".join(para.split()), width=width) or [""])
        out.append("")
    return out[:-1]


def mode_for(item: dict) -> str:
    if "mode" in item:
        return str(item["mode"]).lstrip("0") or "644"
    return "755" if "/bin/" in item["dest"] or "/sbin/" in item["dest"] else "644"


def install_lines(m: Manifest, root_var: str, indent: str = "    ") -> list[str]:
    """Shell lines that install the manifest's install list into $root_var (script build system)."""
    lines = []
    for item in m.install:
        lines.append(f'{indent}install -Dm{mode_for(item)} {q(item["src"])} "{root_var}{item["dest"]}"')
    return lines


def bin_dest(name: str) -> str:
    return f"/usr/bin/{name}"


def file_list(m: Manifest) -> list[str]:
    """Absolute install paths of everything the package ships, excluding docs and licences."""
    paths = [bin_dest(b) for b in m.binaries]
    paths += [i["dest"] for i in m.install]
    return sorted(dict.fromkeys(paths))


def deps(m: Manifest, target: str, kind: str) -> tuple[list[str], list[str]]:
    logical = m.for_target(target, kind)
    mapped, unknown = maps.map_deps(logical, target)
    if kind == "build_requires":
        mapped = list(dict.fromkeys(maps.build_tools(m.build_system, target) + mapped))
    return mapped, unknown


def unknown_note(target: str, kind: str, unknown: list[str]) -> list[str]:
    if not unknown:
        return []
    return [
        f"{target}: {kind} names {', '.join(unknown)} are not in the translation table and were passed through unchanged. "
        f"Set overrides.{target}.{kind} with the exact distribution package names."
    ]


def changelog_date(m: Manifest):
    import datetime

    raw = m.changelog_date or "1970-01-01"
    return datetime.datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)


def rfc2822(m: Manifest) -> str:
    return changelog_date(m).strftime("%a, %d %b %Y 00:00:00 +0000")


def rpm_date(m: Manifest) -> str:
    return changelog_date(m).strftime("%a %b %d %Y")
