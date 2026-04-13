"""Minimal reader and writer for the ar archive format used by .deb files."""

from __future__ import annotations

from dataclasses import dataclass

MAGIC = b"!<arch>\n"
END = b"`\n"


class ArError(ValueError):
    pass


@dataclass(frozen=True)
class Member:
    name: str
    data: bytes
    mtime: int = 0
    uid: int = 0
    gid: int = 0
    mode: int = 0o100644


def _field(value: str | int, width: int) -> bytes:
    raw = str(value).encode("ascii")
    if len(raw) > width:
        raise ArError(f"field value {value!r} does not fit in {width} bytes")
    return raw.ljust(width, b" ")


def write(members: list[Member]) -> bytes:
    out = bytearray(MAGIC)
    for m in members:
        if len(m.name) > 16:
            raise ArError(f"member name too long for a .deb: {m.name!r}")
        out += _field(m.name, 16)
        out += _field(m.mtime, 12)
        out += _field(m.uid, 6)
        out += _field(m.gid, 6)
        out += _field(format(m.mode, "o"), 8)
        out += _field(len(m.data), 10)
        out += END
        out += m.data
        if len(m.data) % 2:
            out += b"\n"
    return bytes(out)


def read(blob: bytes) -> list[Member]:
    if not blob.startswith(MAGIC):
        raise ArError("not an ar archive: bad magic")
    pos = len(MAGIC)
    members: list[Member] = []
    while pos < len(blob):
        header = blob[pos : pos + 60]
        if len(header) < 60:
            raise ArError("truncated member header")
        if header[58:60] != END:
            raise ArError("bad member header terminator")
        try:
            name = header[0:16].decode("ascii").strip()
            mtime = int(header[16:28].decode("ascii").strip() or 0)
            uid = int(header[28:34].decode("ascii").strip() or 0)
            gid = int(header[34:40].decode("ascii").strip() or 0)
            mode = int(header[40:48].decode("ascii").strip() or "0", 8)
            size = int(header[48:58].decode("ascii").strip())
        except ValueError as exc:
            raise ArError(f"unparseable member header: {exc}") from exc
        pos += 60
        data = blob[pos : pos + size]
        if len(data) != size:
            raise ArError(f"member {name!r} is truncated")
        pos += size + (size % 2)
        members.append(Member(name.rstrip("/"), data, mtime, uid, gid, mode))
    return members
