"""Alpine Linux: APKBUILD."""

from __future__ import annotations

from .. import versions
from ..manifest import Manifest
from .common import Rendered, deps, install_lines, q, unknown_note


def render(m: Manifest) -> Rendered:
    notes: list[str] = []
    dep, u1 = deps(m, "alpine", "requires")
    mk, u2 = deps(m, "alpine", "build_requires")
    notes += unknown_note("alpine", "requires", u1) + unknown_note("alpine", "build_requires", u2)
    bs = m.build_system
    exe = (m.binaries or [m.name])[0]
    build: list[str] = []
    package: list[str] = []
    if bs == "make":
        build = ["\tmake"]
        package = ['\tmake DESTDIR="$pkgdir" PREFIX=/usr install']
    elif bs == "cmake":
        build = ["\tcmake -B build -G Ninja -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=/usr", "\tcmake --build build"]
        package = ['\tDESTDIR="$pkgdir" cmake --install build']
    elif bs == "python":
        build = ["\tpython3 -m build --no-isolation --wheel ."]
        package = ['\tpython3 -m installer -d "$pkgdir" dist/*.whl']
    elif bs == "rust":
        e = m.cargo_bin_name or m.name
        build = ["\tcargo build --release --locked"]
        package = [f'\tinstall -Dm755 target/release/{e} "$pkgdir"/usr/bin/{e}']
    elif bs == "go":
        build = ["\texport CGO_ENABLED=0", f"\tgo build -trimpath -o {q(exe)} ."]
        package = [f'\tinstall -Dm755 {q(exe)} "$pkgdir"/usr/bin/{exe}']
    elif bs == "node":
        pkg = m.npm_package or m.name
        build = ["\tnpm pack --silent"]
        package = [f'\tnpm install -g --prefix "$pkgdir"/usr --no-audit --no-fund "$builddir"/{pkg}-{m.version}.tgz']
    else:
        package = install_lines(m, "$pkgdir", indent="\t")
    arch = "noarch" if m.noarch or bs in ("script", "python") else "all"
    ver = versions.alpine(m.version)
    sha512 = m.source_sha512 or "0" * 128
    if not m.source_sha512:
        notes.append("alpine: sha512sums holds a placeholder because no source_sha512 was given. Run 'abuild checksum', or run 'pkgforge generate' with --source-dir or --source-file.")
    lines = [
        f"# Maintainer: {m.maintainer}",
        f"pkgname={m.name}",
        f"pkgver={ver}",
        f"pkgrel={m.release - 1}",
        f"pkgdesc={q(m.summary)}",
        f"url={q(m.homepage)}",
        f'arch="{arch}"',
        f'license="{m.license}"',
        *([f'depends="{" ".join(dep)}"'] if dep else []),
        *([f'makedepends="{" ".join(mk)}"'] if mk else []),
        *([] if m.test_command else ['options="!check"']),
        *([f'builddir="$srcdir/$pkgname-{m.version}"'] if versions.alpine(m.version) != m.version else []),
        f'source="{m.source_name}::{m.url}"' if m.is_remote else f'source="{m.source_name}"',
        "",
    ]
    if build:
        lines += ["build() {"] + build + ["}", ""]
    if m.test_command:
        lines += ["check() {", f"\t{m.test_command}", "}", ""]
    lines += ["package() {"] + (['\tcd "$builddir"'] if not build else []) + package
    for lf in m.license_files:
        lines.append(f'\tinstall -Dm644 {q(lf)} "$pkgdir"/usr/share/licenses/$pkgname/{lf.split("/")[-1]}')
    lines += ["}", "", "sha512sums=\"", f"{sha512}  {m.source_name}", '"', ""]
    return Rendered({"APKBUILD": "\n".join(lines)}, notes)
