"""Cross-check pkgforge's reading of a package against the real dpkg-deb."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import control
from .inspect import load


class VerifyUnavailable(Exception):
    pass


def _dpkg_deb() -> str:
    exe = shutil.which("dpkg-deb")
    if not exe:
        raise VerifyUnavailable("dpkg-deb is not installed on this system")
    return exe


def verify(path: str | Path) -> list[str]:
    """Return a list of discrepancies. Empty means dpkg-deb and pkgforge agree."""
    exe = _dpkg_deb()
    pkg = load(path)
    problems: list[str] = []

    r = subprocess.run([exe, "--field", str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        return [f"dpkg-deb rejected the package: {r.stderr.strip()}"]
    theirs = control.parse(r.stdout)
    for key, value in theirs.items():
        mine = pkg.get(key)
        if mine != value:
            problems.append(f"control field {key}: dpkg-deb says {value!r}, pkgforge read {mine!r}")

    r = subprocess.run([exe, "--contents", str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        problems.append(f"dpkg-deb --contents failed: {r.stderr.strip()}")
    else:
        their_paths = set()
        for ln in r.stdout.splitlines():
            name = ln.split(None, 5)[-1].split(" -> ")[0].split(" link to ")[0]
            their_paths.add(name.lstrip("./").rstrip("/") or ".")
        my_paths = {e.path for e in pkg.entries}
        for extra in sorted(my_paths - their_paths):
            problems.append(f"pkgforge lists {extra!r}, dpkg-deb does not")
        for missing in sorted(their_paths - my_paths):
            problems.append(f"dpkg-deb lists {missing!r}, pkgforge does not")

    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([exe, "-x", str(path), tmp], capture_output=True, text=True)
        if r.returncode != 0:
            problems.append(f"dpkg-deb -x failed: {r.stderr.strip()}")
        else:
            for e in pkg.entries:
                if not e.is_file:
                    continue
                on_disk = Path(tmp) / e.path
                if not on_disk.is_file():
                    problems.append(f"{e.path}: not extracted by dpkg-deb")
                elif hashlib.sha256(on_disk.read_bytes()).hexdigest() != hashlib.sha256(e.content or b"").hexdigest():
                    problems.append(f"{e.path}: content differs from dpkg-deb extraction")
                elif (os.stat(on_disk).st_mode & 0o111 != 0) != bool(e.mode & 0o111):
                    problems.append(f"{e.path}: executable bit differs from dpkg-deb extraction")
    return problems
