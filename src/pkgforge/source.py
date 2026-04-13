"""Deterministic source tarballs and their checksums."""

from __future__ import annotations

import gzip
import hashlib
import io
import os
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", "node_modules", "target", "dist", "build", ".venv", ".mypy_cache"}


class SourceError(Exception):
    pass


@dataclass
class SourceInfo:
    path: Path
    sha256: str
    sha512: str
    blake2b: str
    size: int


def _files(root: Path) -> list[str]:
    git = root / ".git"
    if git.exists():
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
        if r.returncode == 0:
            return sorted(p for p in r.stdout.decode().split("\0") if p and (root / p).is_file())
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel = Path(dirpath).relative_to(root)
        out += [str(rel / f) for f in sorted(filenames) if not f.endswith((".pyc", ".deb", ".rpm"))]
    return sorted(out)


def digest(path: Path) -> SourceInfo:
    data = path.read_bytes()
    return SourceInfo(path, hashlib.sha256(data).hexdigest(), hashlib.sha512(data).hexdigest(), hashlib.blake2b(data).hexdigest(), len(data))


def make_tarball(root: str | Path, name: str, version: str, out_dir: str | Path, filename: str | None = None) -> SourceInfo:
    """Create name-version.tar.gz with a name-version/ prefix. Same input gives the same bytes."""
    root = Path(root)
    if not root.is_dir():
        raise SourceError(f"{root} is not a directory")
    files = _files(root)
    if not files:
        raise SourceError(f"no files found under {root}")
    buf = io.BytesIO()
    prefix = f"{name}-{version}"
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        dirs_done: set[str] = set()
        for rel in files:
            parts = Path(rel).parts
            for i in range(1, len(parts)):
                d = "/".join(parts[:i])
                if d not in dirs_done:
                    dirs_done.add(d)
                    ti = tarfile.TarInfo(f"{prefix}/{d}")
                    ti.type, ti.mode, ti.mtime, ti.uname, ti.gname = tarfile.DIRTYPE, 0o755, 0, "root", "root"
                    tf.addfile(ti)
            full = root / rel
            ti = tarfile.TarInfo(f"{prefix}/{rel}")
            ti.mode = 0o755 if os.access(full, os.X_OK) else 0o644
            ti.mtime, ti.uname, ti.gname = 0, "root", "root"
            data = full.read_bytes()
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / (filename or f"{prefix}.tar.gz")
    target.write_bytes(gzip.compress(buf.getvalue(), compresslevel=9, mtime=0))
    return digest(target)
