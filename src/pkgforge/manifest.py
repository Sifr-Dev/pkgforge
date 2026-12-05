"""The package manifest: one description of a project, rendered for every distribution."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

BUILD_SYSTEMS = ("make", "cmake", "python", "rust", "go", "node", "script")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9+._-]*$")
MAINT_RE = re.compile(r"^(?P<name>[^<>]+?)\s*<(?P<email>[^<>@\s]+@[^<>@\s]+)>$")


class ManifestError(ValueError):
    pass


@dataclass
class Manifest:
    name: str
    version: str
    summary: str
    description: str
    license: str  # SPDX identifier
    homepage: str
    maintainer: str  # "Name <email>"
    build_system: str = "make"
    release: int = 1
    source_url: str = ""  # may use {name} and {version}
    source_sha256: str = ""
    source_sha512: str = ""
    source_filename: str = ""
    binaries: list[str] = field(default_factory=list)
    requires: list[str] = field(default_factory=list)
    build_requires: list[str] = field(default_factory=list)
    install: list[dict] = field(default_factory=list)  # for build_system "script": {src, dest, mode}
    docs: list[str] = field(default_factory=list)  # e.g. ["README.md"]
    man_pages: list[str] = field(default_factory=list)  # e.g. ["greet.1"], installed by the build under the man directory
    license_files: list[str] = field(default_factory=list)
    noarch: bool = False
    gentoo_category: str = "dev-util"
    nix_hash_extra: dict = field(default_factory=dict)  # cargoHash, vendorHash, npmDepsHash
    overrides: dict = field(default_factory=dict)  # per target: {"arch": {"requires": [...]}}
    changelog_date: str = ""  # RFC 2822; empty means a fixed default for reproducible output
    test_command: str = ""  # shell command run in the unpacked source, e.g. "make test"
    cargo_bin_name: str = ""
    npm_package: str = ""

    @property
    def maintainer_name(self) -> str:
        return MAINT_RE.match(self.maintainer).group("name").strip()  # type: ignore[union-attr]

    @property
    def maintainer_email(self) -> str:
        return MAINT_RE.match(self.maintainer).group("email")  # type: ignore[union-attr]

    @property
    def source_name(self) -> str:
        return self.source_filename or f"{self.name}-{self.version}.tar.gz"

    @property
    def is_remote(self) -> bool:
        return "://" in self.url

    @property
    def url(self) -> str:
        return (self.source_url or self.source_name).format(name=self.name, version=self.version)

    def for_target(self, target: str, key: str):
        o = self.overrides.get(target, {})
        return o[key] if key in o else getattr(self, key)


def validate(m: Manifest) -> list[str]:
    errs: list[str] = []
    if not NAME_RE.match(m.name) or len(m.name) < 2:
        errs.append(f"name {m.name!r} must be lowercase letters, digits, + . _ - and at least two characters")
    if not re.match(r"^[0-9][A-Za-z0-9.+_~-]*$", m.version):
        errs.append(f"version {m.version!r} must start with a digit")
    if m.build_system not in BUILD_SYSTEMS:
        errs.append(f"build_system {m.build_system!r} must be one of {', '.join(BUILD_SYSTEMS)}")
    if not MAINT_RE.match(m.maintainer):
        errs.append("maintainer must look like 'Name <user@host.tld>'")
    if not m.summary or len(m.summary) > 80 or m.summary.endswith("."):
        errs.append("summary is required, at most 80 characters, no trailing period")
    if not m.description.strip():
        errs.append("description is required")
    if not m.license:
        errs.append("license (SPDX identifier) is required")
    if not m.homepage.startswith(("http://", "https://")):
        errs.append("homepage must be an http(s) URL")
    if m.release < 1:
        errs.append("release must be 1 or greater")
    if m.build_system == "script" and not m.install:
        errs.append("build_system 'script' needs an install list of {src, dest, mode}")
    for item in m.install:
        if not {"src", "dest"} <= item.keys():
            errs.append(f"install entry {item!r} needs src and dest")
        elif not str(item["dest"]).startswith("/"):
            errs.append(f"install dest {item['dest']!r} must be absolute")
    if not m.binaries and not m.install:
        errs.append("list at least one binary or install entry so file lists can be generated")
    for b in m.binaries:
        if "/" in b:
            errs.append(f"binary {b!r} must be a bare file name installed to the bin directory")
    return errs


def from_dict(data: dict) -> Manifest:
    known = {f for f in Manifest.__dataclass_fields__}  # type: ignore[attr-defined]
    unknown = set(data) - known
    if unknown:
        raise ManifestError(f"unknown manifest keys: {', '.join(sorted(unknown))}")
    missing = [k for k in ("name", "version", "summary", "description", "license", "homepage", "maintainer") if k not in data]
    if missing:
        raise ManifestError(f"missing manifest keys: {', '.join(missing)}")
    m = Manifest(**data)
    errs = validate(m)
    if errs:
        raise ManifestError("; ".join(errs))
    return m


def load(path: str | Path) -> Manifest:
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"{p}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"{p}: top level must be an object")
    return from_dict(data)
