"""Arch Linux: PKGBUILD and .SRCINFO."""

from __future__ import annotations

from .. import versions
from ..manifest import Manifest
from .common import Rendered, bin_dest, deps, install_lines, q, unknown_note


def _arr(items: list[str]) -> str:
    return "(" + " ".join(f"'{i}'" for i in items) + ")"


def _build_package(m: Manifest) -> tuple[list[str], list[str]]:
    d = '    cd "$srcdir/$pkgname-@UP@"'
    bs = m.build_system
    if bs == "make":
        return [d, "    make"], [d, '    make DESTDIR="$pkgdir" PREFIX=/usr install']
    if bs == "cmake":
        return (
            [d, "    cmake -B build -S . -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=/usr", "    cmake --build build"],
            [d, '    DESTDIR="$pkgdir" cmake --install build'],
        )
    if bs == "python":
        return (
            [d, "    python -m build --wheel --no-isolation"],
            [d, '    python -m installer --destdir="$pkgdir" dist/*.whl'],
        )
    if bs == "rust":
        exe = m.cargo_bin_name or m.name
        return (
            [d, "    export RUSTUP_TOOLCHAIN=stable", "    cargo build --release --locked"],
            [d, f'    install -Dm755 "target/release/{exe}" "$pkgdir/usr/bin/{exe}"'],
        )
    if bs == "go":
        exe = (m.binaries or [m.name])[0]
        return (
            [d, "    export CGO_ENABLED=0", f'    go build -trimpath -buildmode=pie -mod=readonly -ldflags "-s -w" -o {q(exe)} .'],
            [d, f'    install -Dm755 {q(exe)} "$pkgdir/usr/bin/{exe}"'],
        )
    if bs == "node":
        pkg = m.npm_package or m.name
        return (
            [d, "    npm pack --silent"],
            [d, f'    npm install -g --prefix "$pkgdir/usr" --no-audit --no-fund "$srcdir/$pkgname-@UP@/{pkg}-@UP@.tgz"'],
        )
    return [], [d] + install_lines(m, "$pkgdir")


def render(m: Manifest) -> Rendered:
    notes: list[str] = []
    dep, u1 = deps(m, "arch", "requires")
    mk, u2 = deps(m, "arch", "build_requires")
    notes += unknown_note("arch", "requires", u1) + unknown_note("arch", "build_requires", u2)
    ver = versions.arch(m.version)
    if ver != m.version:
        notes.append(f"arch: pkgver is {ver} for upstream {m.version}. Pre-releases sort before the release (checked with vercmp).")
    arch = "('any')" if m.noarch or m.build_system == "script" else "('x86_64' 'aarch64')"
    src = f"{m.source_name}::{m.url}" if m.is_remote else m.source_name
    build, package = _build_package(m)
    lic = m.license_files[0] if m.license_files else None
    lines = [
        f"# Maintainer: {m.maintainer}",
        f"pkgname={m.name}",
        f"pkgver={ver}",
        f"pkgrel={m.release}",
        f"pkgdesc={q(m.summary)}",
        f"arch={arch}",
        f"url={q(m.homepage)}",
        f"license={_arr([m.license])}",
        f"depends={_arr(dep)}",
        f"makedepends={_arr(mk)}",
        f'source=("{src}")',
        f"sha256sums=('{m.source_sha256 or 'SKIP'}')",
        "",
    ]
    if build:
        lines += ["build() {"] + build + ["}", ""]
    if m.test_command:
        lines += ["check() {", '    cd "$srcdir/$pkgname-@UP@"', f"    {m.test_command}", "}", ""]
    lines += ["package() {"] + package
    if lic:
        lines.append(f'    install -Dm644 {q(lic)} "$pkgdir/usr/share/licenses/$pkgname/{lic.split("/")[-1]}"')
    lines += ["}", ""]
    if not m.source_sha256:
        notes.append("arch: sha256sums is SKIP because no source_sha256 was given. Run 'pkgforge generate' with --source-dir or --source-file.")
    pkgbuild = "\n".join(lines).replace("@UP@", "$pkgver" if ver == m.version else m.version)

    srcinfo = [
        f"pkgbase = {m.name}",
        f"\tpkgdesc = {m.summary}",
        f"\tpkgver = {ver}",
        f"\tpkgrel = {m.release}",
        f"\turl = {m.homepage}",
        f"\tarch = {'any' if m.noarch or m.build_system == 'script' else 'x86_64'}",
    ]
    if not (m.noarch or m.build_system == "script"):
        srcinfo.append("\tarch = aarch64")
    srcinfo.append(f"\tlicense = {m.license}")
    srcinfo += [f"\tmakedepends = {d}" for d in mk]
    srcinfo += [f"\tdepends = {d}" for d in dep]
    srcinfo.append(f"\tsource = {src}")
    srcinfo.append(f"\tsha256sums = {m.source_sha256 or 'SKIP'}")
    srcinfo += ["", f"pkgname = {m.name}", ""]
    return Rendered({"PKGBUILD": pkgbuild, ".SRCINFO": "\n".join(srcinfo)}, notes)
