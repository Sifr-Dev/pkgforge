"""Gentoo: ebuild, metadata.xml and Manifest."""

from __future__ import annotations

from .. import maps, versions
from ..manifest import Manifest
from .common import Rendered, deps, q, unknown_note


def _dq(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'


def _body(m: Manifest) -> tuple[str, list[str]]:
    bs = m.build_system
    if bs == "make":
        return "", [
            "src_compile() {", "\temake", "}", "",
            "src_install() {", '\temake DESTDIR="${D}" PREFIX="${EPREFIX}/usr" install', "}",
        ]
    if bs == "cmake":
        return "inherit cmake", []
    if bs == "python":
        return "DISTUTILS_USE_PEP517=setuptools\nPYTHON_COMPAT=( python3_{10..13} )\ninherit distutils-r1", []
    if bs == "rust":
        return "inherit cargo", ["src_install() {", "\tcargo_src_install", "}"]
    if bs == "go":
        exe = (m.binaries or [m.name])[0]
        return "inherit go-module", ["src_compile() {", f"\tego build -o {q(exe)} .", "}", "", "src_install() {", f"\tdobin {q(exe)}", "}"]
    if bs == "node":
        return "", ["src_install() {", '\tnpm install -g --prefix "${ED}/usr" --no-audit --no-fund . || die', "}"]
    body = ["src_install() {"]
    for item in m.install:
        d = item["dest"]
        mode = str(item.get("mode", "755" if "/bin/" in d else "644")).lstrip("0") or "644"
        body.append(f'\tinstall -Dm{mode} {q(item["src"])} "${{ED}}{d}" || die')
    body.append("}")
    return "", body


def render(m: Manifest, blake2b: str = "", sha512: str = "", size: int = 0) -> Rendered:
    notes: list[str] = []
    rdep, u1 = deps(m, "gentoo", "requires")
    bdep, u2 = deps(m, "gentoo", "build_requires")
    notes += unknown_note("gentoo", "requires", u1) + unknown_note("gentoo", "build_requires", u2)
    lic = maps.GENTOO_LICENSE.get(m.license)
    if lic is None:
        lic = m.license
        notes.append(f"gentoo: licence {m.license} is not in the translation table. Check it against the Gentoo licences directory.")
    ver = versions.gentoo(m.version)
    inherit, body = _body(m)
    if m.is_remote:
        pv = f"{m.name}-{ver}"
        src_uri = m.url.replace(pv, "${P}") if m.url.rsplit("/", 1)[-1] == f"{pv}.tar.gz" else f"{m.url} -> ${{P}}.tar.gz"
    else:
        src_uri = m.source_name
    lines = ["# Copyright 1999-2026 Gentoo Authors", "# Distributed under the terms of the GNU General Public License v2", "", "EAPI=8", ""]
    if inherit:
        lines += [inherit, ""]
    lines += [
        f"DESCRIPTION={_dq(m.summary)}",
        f"HOMEPAGE={_dq(m.homepage)}",
        f'SRC_URI="{src_uri}"',
        "",
        f"LICENSE={_dq(lic)}",
        'SLOT="0"',
        'KEYWORDS="~amd64 ~arm64"',
        "",
    ]
    if rdep:
        lines.append('RDEPEND="' + "\n\t".join(rdep) + '"')
        lines.append('DEPEND="${RDEPEND}"')
    if bdep:
        lines.append('BDEPEND="' + "\n\t".join(bdep) + '"')
    if rdep or bdep:
        lines.append("")
    lines += body + [""]
    meta = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE pkgmetadata SYSTEM "https://www.gentoo.org/dtd/metadata.dtd">\n'
        "<pkgmetadata>\n"
        f'\t<maintainer type="person">\n\t\t<email>{m.maintainer_email}</email>\n\t\t<name>{m.maintainer_name}</name>\n\t</maintainer>\n'
        f"\t<longdescription>{' '.join(m.description.split())}</longdescription>\n"
        "</pkgmetadata>\n"
    )
    base = f"{m.gentoo_category}/{m.name}"
    files = {f"{base}/{m.name}-{ver}.ebuild": "\n".join(lines), f"{base}/metadata.xml": meta}
    if blake2b:
        dist = f"{m.name}-{ver}.tar.gz" if m.is_remote else m.source_name
        files[f"{base}/Manifest"] = f"DIST {dist} {size} BLAKE2B {blake2b} SHA512 {sha512}\n"
    else:
        notes.append("gentoo: no Manifest was written because no source file was given. Run 'ebuild <file> manifest' after fetching the source.")
    return Rendered(files, notes)
