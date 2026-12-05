"""Debian and Ubuntu: the debian/ source directory."""

from __future__ import annotations

from .. import maps, versions
from ..manifest import Manifest
from .common import Rendered, deps, rfc2822, unknown_note, wrap

COMMON_LICENSES = {"Apache-2.0", "GPL-2", "GPL-2+", "GPL-3", "GPL-3+", "LGPL-2.1", "LGPL-2.1+", "LGPL-3", "LGPL-3+", "MPL-2.0", "AGPL-3", "AGPL-3+"}
EXPAT = (
    "Permission is hereby granted, free of charge, to any person obtaining a copy\n"
    "of this software and associated documentation files (the \"Software\"), to deal\n"
    "in the Software without restriction, including without limitation the rights\n"
    "to use, copy, modify, merge, publish, distribute, sublicense, and/or sell\n"
    "copies of the Software, and to permit persons to whom the Software is\n"
    "furnished to do so, subject to the following conditions:\n\n"
    "The above copyright notice and this permission notice shall be included in\n"
    "all copies or substantial portions of the Software.\n\n"
    "THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\n"
    "IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\n"
    "FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\n"
    "AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\n"
    "LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\n"
    "OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN\n"
    "THE SOFTWARE."
)


def deb_version(m: Manifest, target: str) -> str:
    base = versions.deb(m.version)
    return f"{base}-{m.release}" if target == "debian" else f"{base}-0ubuntu{m.release}"


def _rules(m: Manifest) -> str:
    bs = m.build_system
    pkg = m.name
    dest = f"$(CURDIR)/debian/{pkg}"
    head = "#!/usr/bin/make -f\n\n"
    if bs == "python":
        return head + "%:\n\tdh $@ --buildsystem=pybuild\n"
    if bs == "cmake":
        return head + "%:\n\tdh $@ --buildsystem=cmake\n"
    body = "%:\n\tdh $@\n\n"
    if bs == "make":
        body += f"override_dh_auto_install:\n\t$(MAKE) DESTDIR={dest} PREFIX=/usr install\n\n"
        body += "override_dh_auto_test:\n" + (f"\t{m.test_command}\n" if m.test_command else "")
    elif bs == "rust":
        exe = m.cargo_bin_name or m.name
        body += f"override_dh_auto_build:\n\tcargo build --release --locked\n\noverride_dh_auto_install:\n\tinstall -Dm755 target/release/{exe} {dest}/usr/bin/{exe}\n\noverride_dh_auto_test:\n"
    elif bs == "go":
        exe = (m.binaries or [m.name])[0]
        body += f"override_dh_auto_build:\n\tgo build -trimpath -o {exe} .\n\noverride_dh_auto_install:\n\tinstall -Dm755 {exe} {dest}/usr/bin/{exe}\n\noverride_dh_auto_test:\n"
    elif bs == "node":
        pkg = m.npm_package or m.name
        body += f"override_dh_auto_build:\n\tnpm pack --silent\n\noverride_dh_auto_install:\n\tnpm install -g --prefix {dest}/usr --no-audit --no-fund {pkg}-{m.version}.tgz\n\noverride_dh_auto_test:\n"
    else:
        body += "override_dh_auto_build:\n\noverride_dh_auto_test:\n\noverride_dh_auto_install:\n"
        for item in m.install:
            mode = str(item.get("mode", "755" if "/bin/" in item["dest"] else "644")).lstrip("0") or "644"
            body += f"\tinstall -Dm{mode} {item['src']} {dest}{item['dest']}\n"
    return head + body


def render(m: Manifest, target: str) -> Rendered:
    assert target in ("debian", "ubuntu")
    notes: list[str] = []
    rdep, u1 = deps(m, target, "requires")
    bdep, u2 = deps(m, target, "build_requires")
    notes += unknown_note(target, "requires", u1) + unknown_note(target, "build_requires", u2)
    suite = "unstable" if target == "debian" else "noble"
    ver = deb_version(m, target)
    arch = "all" if m.noarch or m.build_system in ("script", "python") else "any"
    build_deps = ["debhelper-compat (= 13)"] + bdep
    depends = ["${misc:Depends}"] + (["${shlibs:Depends}"] if arch == "any" and m.build_system in ("make", "cmake") else []) + rdep
    if m.build_system == "python":
        depends.append("${python3:Depends}")
    control = [
        f"Source: {m.name}",
        "Section: utils",
        "Priority: optional",
        f"Maintainer: {m.maintainer}",
        "Build-Depends: " + ",\n ".join(build_deps),
        "Standards-Version: 4.7.0",
        f"Homepage: {m.homepage}",
        "Rules-Requires-Root: no",
        "",
        f"Package: {m.name}",
        f"Architecture: {arch}",
        "Depends: " + ",\n ".join(depends),
        f"Description: {m.summary}",
    ] + [" " + (l if l else ".") for l in wrap(m.description, 76)]
    lic = maps.DEBIAN_LICENSE.get(m.license)
    if lic is None:
        lic = m.license
        notes.append(f"{target}: licence {m.license} is not in the translation table. Check the DEP-5 short name.")
    year = rfc2822(m).split()[3]
    copyright_ = [
        "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/",
        f"Upstream-Name: {m.name}",
        f"Source: {m.homepage}",
        "",
        "Files: *",
        f"Copyright: {year} {m.maintainer_name}",
        f"License: {lic}",
        "",
        f"License: {lic}",
    ]
    if lic == "Expat":
        copyright_ += [" " + l if l else " ." for l in EXPAT.split("\n")]
    elif lic in COMMON_LICENSES:
        name = lic.rstrip("+")
        copyright_ += [f" On Debian systems the full text is in /usr/share/common-licenses/{name}."]
    else:
        copyright_ += [" The full licence text is in the upstream source."]
        notes.append(f"{target}: the copyright file does not carry the full text of {lic}. Add it before uploading.")
    changelog = (
        f"{m.name} ({ver}) {suite}; urgency=medium\n\n  * Package version {m.version}.\n\n"
        f" -- {m.maintainer}  {rfc2822(m)}\n"
    )
    files = {
        "debian/control": "\n".join(control) + "\n",
        "debian/rules": _rules(m),
        "debian/changelog": changelog,
        "debian/copyright": "\n".join(copyright_) + "\n",
        "debian/source/format": "3.0 (quilt)\n",
    }
    return Rendered(files, notes)
