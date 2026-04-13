"""Fedora and openSUSE: RPM spec files."""

from __future__ import annotations

from .. import versions
from ..manifest import Manifest
from .common import Rendered, deps, install_lines, rpm_date, unknown_note, wrap


def _sections(m: Manifest, target: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """Return (generate_buildrequires, build, install, extra_files)."""
    bs = m.build_system
    if bs == "make":
        return [], ["%make_build"], ["%make_install PREFIX=%{_prefix}"], []
    if bs == "cmake":
        return [], ["%cmake", "%cmake_build"], ["%cmake_install"], []
    if bs == "python":
        pre = ["%generate_buildrequires", "%pyproject_buildrequires"] if target == "fedora" else []
        files = ["-f %{pyproject_files}"] if target == "fedora" else ["%{python3_sitelib}/*"]
        inst = ["%pyproject_install"] + (["%pyproject_save_files -l " + m.name.replace("-", "_")] if target == "fedora" else [])
        return pre, ["%pyproject_wheel"], inst, files
    if bs == "rust":
        exe = m.cargo_bin_name or m.name
        return [], ["cargo build --release --locked"], [f"install -Dm755 target/release/{exe} %{{buildroot}}%{{_bindir}}/{exe}"], []
    if bs == "go":
        exe = (m.binaries or [m.name])[0]
        return [], [f"go build -trimpath -o {exe} ."], [f"install -Dm755 {exe} %{{buildroot}}%{{_bindir}}/{exe}"], []
    if bs == "node":
        pkg = m.npm_package or m.name
        return [], ["npm pack --silent"], [f"npm install -g --prefix %{{buildroot}}%{{_prefix}} --no-audit --no-fund {pkg}-%{{version}}.tgz"], []
    inst = install_lines(m, "%{buildroot}", indent="")
    return [], [], inst, []


def render(m: Manifest, target: str) -> Rendered:
    assert target in ("fedora", "opensuse")
    notes: list[str] = []
    req, u1 = deps(m, target, "requires")
    breq, u2 = deps(m, target, "build_requires")
    notes += unknown_note(target, "requires", u1) + unknown_note(target, "build_requires", u2)
    ver, rel = versions.rpm(m.version, m.release)
    pre, build, inst, extra = _sections(m, target)
    out: list[str] = []
    if target == "opensuse":
        out += [
            f"#",
            f"# spec file for package {m.name}",
            f"#",
            f"# Copyright (c) 2026 {m.maintainer_name}",
            f"#",
            "",
        ]
    out += [
        f"Name:           {m.name}",
        f"Version:        {ver}",
        f"Release:        {rel}" + ("" if target == "opensuse" else "%{?dist}"),
        f"Summary:        {m.summary}",
        f"License:        {m.license}",
        f"URL:            {m.homepage}",
        f"Source0:        {m.url}",
    ]
    if m.noarch or m.build_system in ("script", "python"):
        out.append("BuildArch:      noarch")
    for b in breq:
        out.append(f"BuildRequires:  {b}")
    for r in req:
        out.append(f"Requires:       {r}")
    out += ["", "%description"] + wrap(m.description) + [""]
    if pre:
        out += pre + [""]
    out += ["%prep", f"%autosetup -n %{{name}}-{m.version}", ""]
    if build:
        out += ["%build"] + build + [""]
    elif m.build_system != "script":
        out += ["%build", ""]
    out += ["%install"] + inst + [""]
    if m.test_command:
        out += ["%check", m.test_command, ""]
    out += ["%files"]
    for lf in m.license_files:
        out.append(f"%license {lf}")
    for d in m.docs:
        out.append(f"%doc {d}")
    out += extra
    for b in m.binaries:
        out.append(f"%{{_bindir}}/{b}")
    for mp in m.man_pages:
        out.append(f"%{{_mandir}}/man{mp.rsplit('.', 1)[-1]}/{mp}*")
    for item in m.install:
        if item["dest"].startswith("/usr/bin/") and item["dest"].split("/")[-1] in m.binaries:
            continue
        out.append(item["dest"].replace("/usr/bin", "%{_bindir}", 1) if item["dest"].startswith("/usr/bin/") else item["dest"])
    out += ["", "%changelog", f"* {rpm_date(m)} {m.maintainer} - {ver}-{rel.replace('%{?dist}', '')}", "- Package for this release", ""]
    return Rendered({f"{m.name}.spec": "\n".join(out)}, notes)
