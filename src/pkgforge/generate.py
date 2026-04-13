"""Render every requested target for one manifest and write the files."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .manifest import Manifest
from .maps import TARGETS
from .source import SourceInfo
from .targets import alpine, arch, debsrc, gentoo, homebrew, nix, rpm, void
from .targets.common import Rendered


def render(m: Manifest, target: str, src: SourceInfo | None = None) -> Rendered:
    if src is not None:
        m = replace(m, source_sha256=src.sha256, source_sha512=src.sha512, source_filename=m.source_filename or src.path.name)
    if target in ("debian", "ubuntu"):
        return debsrc.render(m, target)
    if target == "arch":
        return arch.render(m)
    if target in ("fedora", "opensuse"):
        return rpm.render(m, target)
    if target == "alpine":
        return alpine.render(m)
    if target == "gentoo":
        if src is not None:
            return gentoo.render(m, src.blake2b, src.sha512, src.size)
        return gentoo.render(m)
    if target == "nix":
        return nix.render(m)
    if target == "void":
        return void.render(m)
    if target == "homebrew":
        return homebrew.render(m)
    raise ValueError(f"unknown target {target!r}; choose from {', '.join(TARGETS)}")


def generate(m: Manifest, targets: list[str], out_dir: str | Path, src: SourceInfo | None = None) -> dict[str, Rendered]:
    results: dict[str, Rendered] = {}
    for t in targets:
        r = render(m, t, src)
        base = Path(out_dir) / t
        for rel, text in r.files.items():
            p = base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        results[t] = r
    return results
