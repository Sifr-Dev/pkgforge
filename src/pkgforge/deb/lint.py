"""Lint rules for Debian binary packages. Each finding has a stable code."""

from __future__ import annotations

import hashlib
import posixpath
import re
from dataclasses import dataclass

from . import version as debversion
from .inspect import Package

ARCHES = {
    "all", "amd64", "arm64", "armhf", "armel", "i386", "riscv64", "ppc64el",
    "s390x", "mips64el", "loong64",
}
PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")
MAINT_RE = re.compile(r"^[^<>@]+ <[^<>@\s]+@[^<>@\s]+\.[^<>@\s]+>$")
DEP_ATOM_RE = re.compile(
    r"^[a-z0-9][a-z0-9+.-]+(:[a-z0-9-]+)?\s*(\((<<|<=|=|>=|>>)\s*[^()\s]+\))?\s*(\[[!a-z0-9\s-]+\])?$"
)
REQUIRED = ("Package", "Version", "Architecture", "Maintainer", "Description")
SCRIPTS = ("preinst", "postinst", "prerm", "postrm", "config")


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str  # error, warning, info
    message: str
    path: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "severity": self.severity, "message": self.message, "path": self.path}


def _unit_execstarts(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("ExecStart") and "=" in s:
            value = s.split("=", 1)[1].strip().lstrip("-@+!:")
            if value:
                out.append(value.split()[0])
    return out


def lint(pkg: Package) -> list[Finding]:
    f: list[Finding] = []
    add = lambda code, sev, msg, path="": f.append(Finding(code, sev, msg, path))  # noqa: E731

    # Control fields
    for name in REQUIRED:
        if not pkg.get(name):
            add("E001", "error", f"required control field {name} is missing or empty")
    name = pkg.get("Package") or ""
    if name and not PKG_RE.match(name):
        add("E002", "error", f"invalid package name {name!r}: lowercase letters, digits, + - . only, at least two characters")
    ver = pkg.get("Version")
    if ver:
        try:
            debversion.split(ver)
        except debversion.VersionError as exc:
            add("E003", "error", str(exc))
    arch = pkg.get("Architecture")
    if arch and arch not in ARCHES:
        add("E004", "error", f"unknown Architecture {arch!r}")
    maint = pkg.get("Maintainer")
    if maint and not MAINT_RE.match(maint):
        add("W001", "warning", f"Maintainer should look like 'Name <user@host.tld>', got {maint!r}")
    desc = pkg.get("Description") or ""
    if desc:
        synopsis, _, long_desc = desc.partition("\n")
        if len(synopsis) > 80:
            add("W002", "warning", f"synopsis is {len(synopsis)} characters, keep it at 80 or fewer")
        if synopsis.rstrip().endswith("."):
            add("W002", "warning", "synopsis should not end with a period")
        if not long_desc.strip():
            add("W011", "warning", "no extended description")
    for field_name in ("Depends", "Pre-Depends", "Recommends", "Suggests", "Conflicts", "Breaks", "Replaces", "Provides"):
        value = pkg.get(field_name)
        if not value:
            continue
        for group in value.replace("\n", " ").split(","):
            group = group.strip()
            if not group:
                add("W007", "warning", f"empty entry in {field_name}")
                continue
            for atom in group.split("|"):
                if not DEP_ATOM_RE.match(atom.strip()):
                    add("W007", "warning", f"cannot parse {field_name} entry {atom.strip()!r}")
    if pkg.get("Installed-Size") is None:
        add("I002", "info", "Installed-Size is not set")

    # Data tree
    files = {e.path: e for e in pkg.entries if e.is_file}
    for e in pkg.entries:
        if e.path.startswith("/") or ".." in e.path.split("/"):
            add("E008", "error", "unsafe path in data archive", e.raw_name)
        if e.kind == "hardlink":
            add("W012", "warning", "hard link in data archive", e.path)
        if e.mode & 0o6000 and e.kind != "symlink":
            add("E007", "error", f"setuid or setgid bit set (mode {e.mode:o})", e.path)
        if e.mode & 0o002 and e.kind in ("file", "dir"):
            add("W004", "warning", f"world-writable (mode {e.mode:o})", e.path)
        if (e.uid != 0 or e.gid != 0) and e.path != ".":
            add("W005", "warning", f"owned by {e.uid}:{e.gid}, expected root", e.path)
        if e.path.startswith("usr/local/"):
            add("W009", "warning", "packages must not install into /usr/local", e.path)
        if e.kind == "file" and posixpath.dirname(e.path) in ("usr/bin", "usr/sbin", "bin", "sbin") and not e.mode & 0o111:
            add("W008", "warning", "file in a bin directory is not executable", e.path)

    if name and f"usr/share/doc/{name}/copyright" not in files:
        add("W003", "warning", f"missing usr/share/doc/{name}/copyright")
    if name and not any(
        p in files for p in (f"usr/share/doc/{name}/changelog.gz", f"usr/share/doc/{name}/changelog.Debian.gz")
    ):
        add("I001", "info", f"no changelog under usr/share/doc/{name}")

    # md5sums
    raw_md5 = pkg.control_files.get("md5sums")
    if raw_md5 is None:
        add("W010", "warning", "no md5sums file in the control archive")
    else:
        listed: dict[str, str] = {}
        for ln in raw_md5.decode("utf-8", "replace").splitlines():
            m = re.match(r"^([0-9a-f]{32})  (.+)$", ln)
            if not m:
                add("E005", "error", f"malformed md5sums line {ln!r}")
                continue
            listed[m.group(2)] = m.group(1)
        conf = {c.lstrip("/") for c in _conffiles(pkg)}
        for path, digest in listed.items():
            entry = files.get(path)
            if entry is None:
                add("E005", "error", "md5sums lists a file that is not in the package", path)
            elif hashlib.md5(entry.content or b"").hexdigest() != digest:
                add("E005", "error", "md5sum does not match file content", path)
        for path in files:
            if path not in listed and path not in conf:
                add("W010", "warning", "file has no md5sums entry", path)

    # conffiles
    for c in _conffiles(pkg):
        if not c.startswith("/etc/"):
            add("E010", "error", "conffile outside /etc", c)
        elif c.lstrip("/") not in files:
            add("E010", "error", "conffile is not in the package", c)

    # maintainer scripts
    for s in SCRIPTS:
        data = pkg.control_files.get(s)
        if data is None:
            continue
        first = data.split(b"\n", 1)[0]
        if not first.startswith(b"#!"):
            add("E009", "error", f"{s} has no shebang line", s)
        elif not re.match(rb"#!\s*/(usr/)?bin/(env\s+)?(ba|da|a)?sh\b|#!\s*/usr/bin/(env\s+)?python3", first):
            add("W013", "warning", f"{s} uses an unusual interpreter: {first.decode('utf-8', 'replace')}", s)

    # systemd units
    for path, e in files.items():
        if path.startswith("etc/systemd/system/"):
            add("I003", "info", "units shipped by packages belong in lib/systemd/system or usr/lib/systemd/system", path)
        if re.match(r"^(usr/)?lib/systemd/system/[^/]+\.(service|socket|timer)$", path):
            text = (e.content or b"").decode("utf-8", "replace")
            if not re.search(r"^\[Unit\]", text, re.M):
                add("E011", "error", "unit file has no [Unit] section", path)
            if path.endswith(".service"):
                starts = _unit_execstarts(text)
                if not starts:
                    add("W014", "warning", "service has no ExecStart", path)
                for exe in starts:
                    if not exe.startswith("/"):
                        add("E011", "error", f"ExecStart must use an absolute path, got {exe!r}", path)
                    elif exe.startswith(("/usr/", "/bin/", "/sbin/", "/opt/")) and exe.lstrip("/") not in files and not exe.startswith(("/usr/bin/env", "/bin/sh", "/bin/bash", "/usr/bin/python3")):
                        add("W015", "warning", f"ExecStart binary {exe} is not shipped by this package", path)
    return f


def _conffiles(pkg: Package) -> list[str]:
    raw = pkg.control_files.get("conffiles")
    if not raw:
        return []
    return [ln.strip() for ln in raw.decode("utf-8", "replace").splitlines() if ln.strip()]
