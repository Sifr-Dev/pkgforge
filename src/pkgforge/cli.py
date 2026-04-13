"""pkgforge command line: generate, source, init, check and the deb tools."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import __version__, manifest
from .deb import debcli
from .detect import detect
from .generate import generate
from .maps import TARGETS
from .source import SourceError, digest, make_tarball


def _load(path: str) -> manifest.Manifest | None:
    try:
        return manifest.load(path)
    except manifest.ManifestError as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return None


def _cmd_check(a: argparse.Namespace) -> int:
    m = _load(a.manifest_opt or a.manifest)
    if m is None:
        return 2
    print(f"{m.name} {m.version}: manifest is valid")
    return 0


def _cmd_init(a: argparse.Namespace) -> int:
    d = detect(a.dir)
    out = Path(a.dir) / "pkgforge.json"
    if out.exists() and not a.force:
        print(f"pkgforge: {out} exists, use --force to replace it", file=sys.stderr)
        return 2
    out.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}. Review the maintainer, homepage, summary and binaries before generating.")
    return 0


def _cmd_source(a: argparse.Namespace) -> int:
    m = _load(a.manifest)
    if m is None:
        return 2
    try:
        info = make_tarball(a.dir, m.name, m.version, a.out)
    except SourceError as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 2
    print(info.path)
    print(f"sha256  {info.sha256}\nsha512  {info.sha512}\nblake2b {info.blake2b}")
    return 0


def _cmd_generate(a: argparse.Namespace) -> int:
    m = _load(a.manifest)
    if m is None:
        return 2
    targets = list(TARGETS) if a.target == ["all"] else a.target
    bad = [t for t in targets if t not in TARGETS]
    if bad:
        print(f"pkgforge: unknown target {', '.join(bad)}; choose from {', '.join(TARGETS)}", file=sys.stderr)
        return 2
    src = None
    try:
        if a.source_dir:
            src = make_tarball(a.source_dir, m.name, m.version, a.out)
        elif a.source_file:
            src = digest(Path(a.source_file))
    except (SourceError, OSError) as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 2
    results = generate(m, targets, a.out, src)
    for t, r in results.items():
        print(f"{t}: {len(r.files)} file(s) written under {Path(a.out) / t}")
        for n in r.notes:
            print(f"  note: {n}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "deb":
        return debcli.main(argv[1:])
    p = argparse.ArgumentParser(prog="pkgforge", description="Generate native packaging for ten Linux distributions from one manifest.")
    p.add_argument("--version", action="version", version=f"pkgforge {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init", help="write a starting pkgforge.json by reading the project")
    i.add_argument("dir", nargs="?", default=".")
    i.add_argument("--force", action="store_true")
    i.set_defaults(fn=_cmd_init)
    c = sub.add_parser("check", help="validate a manifest")
    c.add_argument("manifest", nargs="?", default="pkgforge.json")
    c.add_argument("-m", "--manifest-file", dest="manifest_opt")
    c.set_defaults(fn=_cmd_check)
    s = sub.add_parser("source", help="write a reproducible source tarball and print its checksums")
    s.add_argument("dir", nargs="?", default=".")
    s.add_argument("-m", "--manifest", default="pkgforge.json")
    s.add_argument("-o", "--out", default=".")
    s.set_defaults(fn=_cmd_source)
    g = sub.add_parser("generate", help="write recipes for one or more targets")
    g.add_argument("-m", "--manifest", default="pkgforge.json")
    g.add_argument("-t", "--target", nargs="+", default=["all"], help="target names or 'all'")
    g.add_argument("-o", "--out", default="pkgforge-out")
    grp = g.add_mutually_exclusive_group()
    grp.add_argument("--source-dir", help="build the source tarball from this directory and fill in checksums")
    grp.add_argument("--source-file", help="use an existing tarball for the checksums")
    g.set_defaults(fn=_cmd_generate)
    sub.add_parser("deb", help="build, inspect, lint and verify .deb files (see 'pkgforge deb --help')")
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
