"""Void Linux: xbps-src template."""

from __future__ import annotations

from .. import versions
from ..manifest import Manifest
from .common import Rendered, deps, q, unknown_note


def render(m: Manifest) -> Rendered:
    notes: list[str] = []
    rdep, u1 = deps(m, "void", "requires")
    bdep, u2 = deps(m, "void", "build_requires")
    notes += unknown_note("void", "requires", u1) + unknown_note("void", "build_requires", u2)
    bs = m.build_system
    style = {"make": "gnu-makefile", "cmake": "cmake", "python": "python3-pep517", "rust": "cargo", "go": "go"}.get(bs)
    ver = versions.void(m.version)
    lines = [f"# Template file for '{m.name}'", f"pkgname={m.name}", f"version={ver}", f"revision={m.release}"]
    if style:
        lines.append(f"build_style={style}")
    if bs == "make":
        lines.append('make_install_args="PREFIX=/usr"')
    if bs == "go":
        lines.append(f"go_import_path={m.homepage.replace('https://', '').rstrip('/')}")
    hostmk = ["python3-setuptools", "python3-wheel"] if bs == "python" else bdep
    if hostmk:
        lines.append(f'hostmakedepends="{" ".join(hostmk)}"')
    if rdep:
        lines.append(f'depends="{" ".join(rdep)}"')
    dist = (m.url if m.is_remote else m.source_name).replace(m.version, "${version}" if versions.void(m.version) == m.version else m.version)
    lines += [
        f"short_desc={q(m.summary)}",
        f"maintainer={q(m.maintainer)}",
        f'license="{m.license}"',
        f'homepage="{m.homepage}"',
        f'distfiles="{dist}"',
        *([f'wrksrc="{m.name}-{m.version}"'] if versions.void(m.version) != m.version else []),
        f"checksum={m.source_sha256 or '0' * 64}",
    ]
    if not m.source_sha256:
        notes.append("void: checksum holds a placeholder because no source_sha256 was given.")
    if bs in ("script", "node"):
        lines += ["", "do_install() {"]
        if bs == "script":
            for item in m.install:
                mode = str(item.get("mode", "755" if "/bin/" in item["dest"] else "644")).lstrip("0") or "644"
                lines.append(f'\tvinstall {q(item["src"])} {mode} {q(item["dest"].rsplit("/", 1)[0].lstrip("/"))} {q(item["dest"].rsplit("/", 1)[1])}')
        else:
            pkg = m.npm_package or m.name
            lines.append("\tnpm pack --silent")
            lines.append(f'\tnpm install -g --prefix "${{DESTDIR}}/usr" --no-audit --no-fund {pkg}-${{version}}.tgz')
        lines.append("}")
    if m.license_files:
        lines += ["", "post_install() {"] + [f"\tvlicense {q(lf)}" for lf in m.license_files] + ["}"]
    lines.append("")
    return Rendered({f"srcpkgs/{m.name}/template": "\n".join(lines)}, notes)
