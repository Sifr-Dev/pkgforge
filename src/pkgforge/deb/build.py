"""Build a Debian binary package from a source tree, without calling dpkg.

Tree layout: a directory holding a DEBIAN/ folder (control, optional conffiles,
preinst, postinst, prerm, postrm, triggers) and the files to install beside it.
The build is reproducible: ownership is root, timestamps are clamped to
SOURCE_DATE_EPOCH (default 0), members are sorted and gzip carries no mtime.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import os
import stat
import tarfile
from pathlib import Path

from . import ar, control

MAINTAINER_SCRIPTS = ("preinst", "postinst", "prerm", "postrm", "config")
CONTROL_EXTRAS = ("conffiles", "triggers", "shlibs", "symbols", "templates")


class BuildError(Exception):
    pass


def _epoch() -> int:
    raw = os.environ.get("SOURCE_DATE_EPOCH", "0")
    try:
        return max(0, int(raw))
    except ValueError as exc:
        raise BuildError(f"SOURCE_DATE_EPOCH is not an integer: {raw!r}") from exc


def _gz(data: bytes) -> bytes:
    return gzip.compress(data, compresslevel=9, mtime=0)


def _info(name: str, epoch: int, mode: int, kind: bytes = tarfile.REGTYPE) -> tarfile.TarInfo:
    ti = tarfile.TarInfo(name)
    ti.mtime = epoch
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = "root"
    ti.mode = mode
    ti.type = kind
    return ti


def _tar(entries: list[tuple[tarfile.TarInfo, bytes | None]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for ti, payload in entries:
            if payload is not None:
                ti.size = len(payload)
                tf.addfile(ti, io.BytesIO(payload))
            else:
                tf.addfile(ti)
    return buf.getvalue()


def _walk(root: Path) -> list[Path]:
    """Every path below root except DEBIAN, sorted, directories before their children."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        rel = Path(dirpath).relative_to(root)
        if rel == Path("."):
            dirnames[:] = [d for d in dirnames if d != "DEBIAN"]
        dirnames.sort()
        for d in dirnames:
            found.append(rel / d)
        for f in sorted(filenames):
            found.append(rel / f)
    return sorted(found, key=lambda p: p.parts)


def _normalise_mode(path: Path, st: os.stat_result) -> int:
    if stat.S_ISDIR(st.st_mode):
        return 0o755
    return 0o755 if st.st_mode & 0o111 else 0o644


def build_data(root: Path, epoch: int) -> tuple[bytes, dict[str, bytes], int, list[str]]:
    """Return (data tar bytes, regular file contents by path, installed size KiB, conffile candidates)."""
    entries: list[tuple[tarfile.TarInfo, bytes | None]] = [(_info("./", epoch, 0o755, tarfile.DIRTYPE), None)]
    contents: dict[str, bytes] = {}
    total = 0
    etc_files: list[str] = []
    for rel in _walk(root):
        full = root / rel
        st = os.lstat(full)
        name = "./" + "/".join(rel.parts)
        if stat.S_ISLNK(st.st_mode):
            ti = _info(name, epoch, 0o777, tarfile.SYMTYPE)
            ti.linkname = os.readlink(full)
            entries.append((ti, None))
        elif stat.S_ISDIR(st.st_mode):
            entries.append((_info(name + "/", epoch, 0o755, tarfile.DIRTYPE), None))
            total += 4
        elif stat.S_ISREG(st.st_mode):
            payload = full.read_bytes()
            entries.append((_info(name, epoch, _normalise_mode(full, st)), payload))
            contents["/".join(rel.parts)] = payload
            total += -(-len(payload) // 1024) or 0
            if rel.parts[0] == "etc":
                etc_files.append("/" + "/".join(rel.parts))
        else:
            raise BuildError(f"unsupported file type: {rel}")
    return _tar(entries), contents, total, etc_files


def build(root: str | os.PathLike[str], out_dir: str | os.PathLike[str] = ".") -> Path:
    root = Path(root)
    debian = root / "DEBIAN"
    ctl_path = debian / "control"
    if not ctl_path.is_file():
        raise BuildError(f"{ctl_path} not found")
    try:
        fields = control.parse(ctl_path.read_text(encoding="utf-8"))
    except control.ControlError as exc:
        raise BuildError(f"control: {exc}") from exc
    epoch = _epoch()
    data_tar, contents, size_kib, etc_files = build_data(root, epoch)

    if control.get(fields, "Installed-Size") is None:
        fields["Installed-Size"] = str(size_kib)

    conffiles: list[str] = []
    cf = debian / "conffiles"
    if cf.is_file():
        conffiles = [ln.strip() for ln in cf.read_text().splitlines() if ln.strip()]
    else:
        conffiles = etc_files

    md5_lines = []
    for path in sorted(contents):
        if "/" + path in conffiles:
            continue
        md5_lines.append(f"{hashlib.md5(contents[path]).hexdigest()}  {path}")

    ctl_entries: list[tuple[tarfile.TarInfo, bytes | None]] = [(_info("./", epoch, 0o755, tarfile.DIRTYPE), None)]
    ctl_entries.append((_info("./control", epoch, 0o644), control.render(fields).encode()))
    if conffiles:
        ctl_entries.append((_info("./conffiles", epoch, 0o644), ("\n".join(conffiles) + "\n").encode()))
    if md5_lines:
        ctl_entries.append((_info("./md5sums", epoch, 0o644), ("\n".join(md5_lines) + "\n").encode()))
    for name in MAINTAINER_SCRIPTS + CONTROL_EXTRAS:
        if name == "conffiles":
            continue
        p = debian / name
        if p.is_file():
            mode = 0o755 if name in MAINTAINER_SCRIPTS else 0o644
            ctl_entries.append((_info("./" + name, epoch, mode), p.read_bytes()))
    ctl_tar = _tar(ctl_entries)

    pkg = control.get(fields, "Package")
    ver = control.get(fields, "Version")
    arch = control.get(fields, "Architecture")
    if not (pkg and ver and arch):
        raise BuildError("control must set Package, Version and Architecture")
    fname = f"{pkg}_{ver.split(':', 1)[-1]}_{arch}.deb"
    blob = ar.write(
        [
            ar.Member("debian-binary", b"2.0\n", epoch),
            ar.Member("control.tar.gz", _gz(ctl_tar), epoch),
            ar.Member("data.tar.gz", _gz(data_tar), epoch),
        ]
    )
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / fname
    target.write_bytes(blob)
    return target
