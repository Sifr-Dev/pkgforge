"""Command line interface: pkgforge build | inspect | lint | verify | vercmp."""

from __future__ import annotations

import argparse
import json
import sys

from .. import __version__
from . import version
from .build import BuildError, build
from .inspect import InspectError, load
from .lint import lint
from .verify import VerifyUnavailable, verify


def _cmd_build(a: argparse.Namespace) -> int:
    try:
        out = build(a.tree, a.out)
    except BuildError as exc:
        print(f"pkgforge: build failed: {exc}", file=sys.stderr)
        return 2
    print(out)
    return 0


def _cmd_inspect(a: argparse.Namespace) -> int:
    try:
        pkg = load(a.deb)
    except InspectError as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 2
    if a.format == "json":
        doc = {
            "control": pkg.control,
            "members": pkg.members,
            "files": [
                {"path": e.path, "kind": e.kind, "mode": format(e.mode, "o"), "uid": e.uid, "gid": e.gid, "size": e.size}
                for e in pkg.entries
            ],
        }
        print(json.dumps(doc, indent=2, ensure_ascii=False))
        return 0
    print(f"{pkg.filename}")
    for k, v in pkg.control.items():
        first, *rest = v.split("\n")
        print(f"  {k}: {first}")
        for extra in rest:
            print(f"    {extra}")
    print("  files:")
    for e in pkg.entries:
        print(f"    {e.mode:06o} {e.uid}/{e.gid} {e.size:>8} {e.path}{' -> ' + e.linkname if e.linkname else ''}")
    return 0


def _cmd_lint(a: argparse.Namespace) -> int:
    worst = 0
    results = {}
    for path in a.deb:
        try:
            findings = lint(load(path))
        except InspectError as exc:
            print(f"pkgforge: {exc}", file=sys.stderr)
            return 2
        results[path] = findings
        if any(f.severity == "error" for f in findings):
            worst = max(worst, 1)
        if a.strict and any(f.severity == "warning" for f in findings):
            worst = max(worst, 1)
    if a.format == "json":
        print(json.dumps({p: [f.to_dict() for f in fs] for p, fs in results.items()}, indent=2, ensure_ascii=False))
    else:
        for path, findings in results.items():
            if not findings:
                print(f"{path}: clean")
            for f in findings:
                where = f" ({f.path})" if f.path else ""
                print(f"{path}: {f.severity[0].upper()}: {f.code}: {f.message}{where}")
    return worst


def _cmd_verify(a: argparse.Namespace) -> int:
    try:
        problems = verify(a.deb)
    except VerifyUnavailable as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 3
    except InspectError as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 2
    for p in problems:
        print(f"MISMATCH: {p}")
    if not problems:
        print("dpkg-deb and pkgforge agree")
    return 1 if problems else 0


def _cmd_vercmp(a: argparse.Namespace) -> int:
    try:
        c = version.compare(a.a, a.b)
    except version.VersionError as exc:
        print(f"pkgforge: {exc}", file=sys.stderr)
        return 2
    print({-1: "<", 0: "=", 1: ">"}[c])
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pkgforge", description="Build, inspect, lint and verify .deb packages.")
    p.add_argument("--version", action="version", version=f"pkgforge {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build a .deb from a source tree with a DEBIAN/ folder")
    b.add_argument("tree")
    b.add_argument("-o", "--out", default=".")
    b.set_defaults(fn=_cmd_build)

    i = sub.add_parser("inspect", help="show control fields and file list")
    i.add_argument("deb")
    i.add_argument("--format", choices=("text", "json"), default="text")
    i.set_defaults(fn=_cmd_inspect)

    l = sub.add_parser("lint", help="check packages against policy rules")
    l.add_argument("deb", nargs="+")
    l.add_argument("--format", choices=("text", "json"), default="text")
    l.add_argument("--strict", action="store_true", help="treat warnings as failures")
    l.set_defaults(fn=_cmd_lint)

    v = sub.add_parser("verify", help="compare pkgforge's reading with dpkg-deb")
    v.add_argument("deb")
    v.set_defaults(fn=_cmd_verify)

    c = sub.add_parser("vercmp", help="compare two Debian versions")
    c.add_argument("a")
    c.add_argument("b")
    c.set_defaults(fn=_cmd_vercmp)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
