"""Homebrew: formula."""

from __future__ import annotations

from .. import versions
from ..manifest import Manifest
from .common import Rendered, deps, unknown_note


def _class_name(name: str) -> str:
    out = []
    for part in name.replace("_", "-").replace(".", "-").replace("+", "x").split("-"):
        out.append(part[:1].upper() + part[1:])
    return "".join(out)


def _rb(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("#{", "\\#{") + '"'


def render(m: Manifest) -> Rendered:
    notes: list[str] = []
    rdep, u1 = deps(m, "homebrew", "requires")
    bdep, u2 = deps(m, "homebrew", "build_requires")
    notes += unknown_note("homebrew", "requires", u1) + unknown_note("homebrew", "build_requires", u2)
    bs = m.build_system
    exe = (m.binaries or [m.name])[0]
    install: list[str]
    if bs == "make":
        install = ['    system "make", "install", "PREFIX=#{prefix}"']
    elif bs == "cmake":
        install = ['    system "cmake", "-S", ".", "-B", "build", *std_cmake_args', '    system "cmake", "--build", "build"', '    system "cmake", "--install", "build"']
    elif bs == "python":
        install = ['    virtualenv_install_with_resources']
    elif bs == "rust":
        install = ['    system "cargo", "install", *std_cargo_args']
    elif bs == "go":
        install = [f'    system "go", "build", *std_go_args(ldflags: "-s -w")']
    elif bs == "node":
        install = ['    system "npm", "install", *std_npm_args', '    bin.install_symlink Dir["#{libexec}/bin/*"]']
    else:
        install = []
        for item in m.install:
            d = item["dest"]
            if d.startswith("/usr/bin/"):
                install.append(f'    bin.install {_rb(item["src"])} => {_rb(d.split("/")[-1])}')
            else:
                install.append(f'    (prefix/{_rb(d.lstrip("/").replace("usr/", "", 1))}).install {_rb(item["src"])}'.replace("(prefix/", "(prefix/").replace(").install", ").install") )
    ver = versions.homebrew(m.version)
    lines = [f"class {_class_name(m.name)} < Formula", f"  desc {_rb(m.summary)}", f"  homepage {_rb(m.homepage)}", f"  url {_rb(m.url)}"]
    if m.version != ver:
        lines.append(f"  version {_rb(ver)}")
    lines.append(f'  sha256 "{m.source_sha256 or "0" * 64}"')
    lines.append(f"  license {_rb(m.license)}")
    if not m.source_sha256:
        notes.append("homebrew: sha256 holds a placeholder because no source_sha256 was given.")
    lines.append("")
    for d in bdep:
        lines.append(f'  depends_on {_rb(d)} => :build')
    for d in rdep:
        lines.append(f"  depends_on {_rb(d)}")
    if bdep or rdep:
        lines.append("")
    lines += ["  def install"] + install + ["  end", "", "  test do", f'    assert_predicate bin/{_rb(exe)}, :exist?', "  end", "end", ""]
    return Rendered({f"Formula/{m.name[0]}/{m.name}.rb" if False else f"{m.name}.rb": "\n".join(lines)}, notes)
