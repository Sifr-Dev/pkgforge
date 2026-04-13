"""Infer a starting manifest from the files in a project directory."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .manifest import MAINT_RE


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _first(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.M)
    return m.group(1) if m else ""


def detect(root: str | Path) -> dict:
    """Return a manifest dict. Fields that cannot be found are left as obvious placeholders."""
    root = Path(root)
    d: dict = {"name": root.resolve().name.lower(), "version": "0.1.0", "summary": "", "description": "",
               "license": "MIT", "homepage": "https://example.org/" + root.resolve().name.lower(),
               "maintainer": "Your Name <you@example.org>", "build_system": "make", "binaries": []}
    if (root / "Cargo.toml").exists():
        t = _read(root / "Cargo.toml")
        d.update(build_system="rust", name=_first(r'^name\s*=\s*"([^"]+)"', t) or d["name"],
                 version=_first(r'^version\s*=\s*"([^"]+)"', t) or d["version"],
                 summary=_first(r'^description\s*=\s*"([^"]+)"', t), license=_first(r'^license\s*=\s*"([^"]+)"', t) or d["license"])
        d["binaries"] = [d["name"]]
    elif (root / "go.mod").exists():
        mod = _first(r"^module\s+(\S+)", _read(root / "go.mod"))
        d.update(build_system="go", name=mod.rsplit("/", 1)[-1].lower() or d["name"])
        d["binaries"] = [d["name"]]
    elif (root / "package.json").exists():
        try:
            pj = json.loads(_read(root / "package.json"))
        except json.JSONDecodeError:
            pj = {}
        bins = pj.get("bin", {})
        d.update(build_system="node", name=str(pj.get("name", d["name"])).split("/")[-1].lower(),
                 version=pj.get("version", d["version"]), summary=pj.get("description", ""),
                 license=pj.get("license", d["license"]))
        d["binaries"] = list(bins) if isinstance(bins, dict) else [d["name"]]
    elif (root / "pyproject.toml").exists():
        t = _read(root / "pyproject.toml")
        d.update(build_system="python", name=_first(r'^name\s*=\s*"([^"]+)"', t).lower() or d["name"],
                 version=_first(r'^version\s*=\s*"([^"]+)"', t) or d["version"],
                 summary=_first(r'^description\s*=\s*"([^"]+)"', t))
        scripts = re.search(r"\[project\.scripts\]\n((?:.+\n)+)", t)
        d["binaries"] = re.findall(r'^([\w.-]+)\s*=', scripts.group(1), re.M) if scripts else []
    elif (root / "CMakeLists.txt").exists():
        t = _read(root / "CMakeLists.txt")
        d.update(build_system="cmake", name=_first(r"project\(\s*([\w.+-]+)", t).lower() or d["name"],
                 version=_first(r"project\([^)]*?VERSION\s+([0-9][\w.]*)", t) or d["version"])
        d["binaries"] = [d["name"]]
    elif (root / "Makefile").exists():
        d["build_system"] = "make"
    for lic_name in ("LICENSE", "LICENSE.txt", "COPYING"):
        if (root / lic_name).exists():
            d["license_files"] = [lic_name]
            break
    docs = [n for n in ("README.md", "README") if (root / n).exists()]
    if docs:
        d["docs"] = docs
    d["description"] = d["summary"] or "Describe the project here."
    d["summary"] = (d["summary"] or "Describe the project here").rstrip(".")[:80]
    return d
