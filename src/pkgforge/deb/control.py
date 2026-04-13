"""Parse and render Debian control paragraphs (RFC 822 style, with continuation lines)."""

from __future__ import annotations


class ControlError(ValueError):
    pass


def parse(text: str) -> dict[str, str]:
    """Parse one paragraph. Field names keep their original case in the keys.

    Continuation lines (starting with space or tab) are appended to the value
    with a newline. A line holding only " ." becomes an empty line.
    """
    fields: dict[str, str] = {}
    current: str | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() and current is None:
            continue
        if not line.strip():
            raise ControlError(f"line {lineno}: blank line inside a single paragraph")
        if line.startswith("#"):
            continue
        if line[0] in " \t":
            if current is None:
                raise ControlError(f"line {lineno}: continuation line before any field")
            body = line[1:]
            fields[current] += "\n" + ("" if body.strip() == "." else body)
            continue
        if ":" not in line:
            raise ControlError(f"line {lineno}: expected 'Field: value', got {line!r}")
        name, _, value = line.partition(":")
        if not name or any(c.isspace() for c in name):
            raise ControlError(f"line {lineno}: invalid field name {name!r}")
        key = _existing_key(fields, name) or name
        if key in fields:
            raise ControlError(f"line {lineno}: duplicate field {name!r}")
        fields[key] = value.strip()
        current = key
    return fields


def _existing_key(fields: dict[str, str], name: str) -> str | None:
    lower = name.lower()
    for key in fields:
        if key.lower() == lower:
            return key
    return None


def get(fields: dict[str, str], name: str, default: str | None = None) -> str | None:
    key = _existing_key(fields, name)
    return fields[key] if key else default


_ORDER = [
    "Package", "Source", "Version", "Architecture", "Maintainer", "Installed-Size",
    "Depends", "Pre-Depends", "Recommends", "Suggests", "Conflicts", "Breaks",
    "Replaces", "Provides", "Section", "Priority", "Homepage", "Description",
]


def render(fields: dict[str, str]) -> str:
    """Render fields in the conventional order, other fields after, sorted."""
    lowered = {k.lower(): k for k in fields}
    ordered: list[str] = []
    for name in _ORDER:
        if name.lower() in lowered:
            ordered.append(lowered.pop(name.lower()))
    ordered.extend(sorted(lowered.values()))
    lines: list[str] = []
    for key in ordered:
        value = fields[key]
        first, *rest = value.split("\n")
        lines.append(f"{key}: {first}".rstrip())
        for extra in rest:
            lines.append(" " + (extra if extra.strip() else "."))
    return "\n".join(lines) + "\n"
