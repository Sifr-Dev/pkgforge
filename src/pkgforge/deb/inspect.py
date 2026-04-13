"""Read a .deb into a structured, in-memory Package."""

from __future__ import annotations

import bz2
import gzip
import io
import lzma
import tarfile
from dataclasses import dataclass, field
from pathlib import Path

from . import ar, control


class InspectError(Exception):
    pass


@dataclass
class Entry:
    path: str  # normalised, no leading "./", directories without trailing slash
    raw_name: str
    kind: str  # file, dir, symlink, hardlink, other
    mode: int
    uid: int
    gid: int
    uname: str
    gname: str
    size: int
    mtime: int
    linkname: str = ""
    content: bytes | None = None

    @property
    def is_file(self) -> bool:
        return self.kind == "file"


@dataclass
class Package:
    filename: str
    members: list[str]
    control: dict[str, str]
    control_files: dict[str, bytes] = field(default_factory=dict)
    entries: list[Entry] = field(default_factory=list)

    def get(self, name: str, default: str | None = None) -> str | None:
        return control.get(self.control, name, default)

    def file(self, path: str) -> Entry | None:
        for e in self.entries:
            if e.path == path.lstrip("/"):
                return e
        return None


def _decompress(name: str, data: bytes) -> bytes:
    if name.endswith(".gz"):
        return gzip.decompress(data)
    if name.endswith(".xz"):
        return lzma.decompress(data)
    if name.endswith(".bz2"):
        return bz2.decompress(data)
    if name.endswith(".zst"):
        raise InspectError(f"{name}: zstd members are not supported without a third-party module")
    if name.endswith(".tar"):
        return data
    raise InspectError(f"unknown member compression: {name}")


def _kind(ti: tarfile.TarInfo) -> str:
    if ti.isreg():
        return "file"
    if ti.isdir():
        return "dir"
    if ti.issym():
        return "symlink"
    if ti.islnk():
        return "hardlink"
    return "other"


def _norm(name: str) -> str:
    n = name
    while n.startswith("./"):
        n = n[2:]
    return n.rstrip("/") if n not in ("", ".") else "."


def read_entries(tar_bytes: bytes, with_content: bool = True) -> list[Entry]:
    out: list[Entry] = []
    try:
        tf = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:")
    except tarfile.TarError as exc:
        raise InspectError(f"cannot read tar: {exc}") from exc
    with tf:
        for ti in tf:
            content = None
            if with_content and ti.isreg():
                fh = tf.extractfile(ti)
                content = fh.read() if fh else b""
            out.append(
                Entry(
                    path=_norm(ti.name),
                    raw_name=ti.name,
                    kind=_kind(ti),
                    mode=ti.mode,
                    uid=ti.uid,
                    gid=ti.gid,
                    uname=ti.uname,
                    gname=ti.gname,
                    size=ti.size,
                    mtime=int(ti.mtime),
                    linkname=ti.linkname,
                    content=content,
                )
            )
    return out


def load(path: str | Path) -> Package:
    p = Path(path)
    try:
        members = ar.read(p.read_bytes())
    except (OSError, ar.ArError) as exc:
        raise InspectError(f"{p}: {exc}") from exc
    names = [m.name for m in members]
    if not members or members[0].name != "debian-binary":
        raise InspectError("first ar member must be debian-binary")
    version = members[0].data.decode("ascii", "replace").strip()
    if not version.startswith("2."):
        raise InspectError(f"unsupported debian-binary version {version!r}")
    ctl = next((m for m in members if m.name.startswith("control.tar")), None)
    dat = next((m for m in members if m.name.startswith("data.tar")), None)
    if ctl is None or dat is None:
        raise InspectError("missing control.tar.* or data.tar.* member")
    control_entries = read_entries(_decompress(ctl.name, ctl.data))
    control_files = {e.path: e.content or b"" for e in control_entries if e.is_file}
    if "control" not in control_files:
        raise InspectError("control archive has no control file")
    try:
        fields = control.parse(control_files["control"].decode("utf-8"))
    except (UnicodeDecodeError, control.ControlError) as exc:
        raise InspectError(f"control file: {exc}") from exc
    entries = read_entries(_decompress(dat.name, dat.data))
    return Package(str(p), names, fields, control_files, entries)
