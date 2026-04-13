"""Nix: default.nix for nixpkgs-style callPackage."""

from __future__ import annotations

import base64
import binascii

from .. import maps, versions
from ..manifest import Manifest
from .common import Rendered, deps, install_lines, unknown_note


def sri_sha256(hex_digest: str) -> str:
    try:
        raw = binascii.unhexlify(hex_digest)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"not a hex sha256: {hex_digest!r}") from exc
    if len(raw) != 32:
        raise ValueError("sha256 must be 32 bytes")
    return "sha256-" + base64.b64encode(raw).decode()


def _q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("${", "\\${") + '"'


def render(m: Manifest) -> Rendered:
    notes: list[str] = []
    rdep, u1 = deps(m, "nix", "requires")
    bdep, u2 = deps(m, "nix", "build_requires")
    notes += unknown_note("nix", "requires", u1) + unknown_note("nix", "build_requires", u2)
    lic = maps.NIX_LICENSE.get(m.license)
    if lic is None:
        lic = "unfree"
        notes.append(f"nix: licence {m.license} is not in the translation table, meta.license is set to unfree. Fix it by hand.")
    ver = versions.nix(m.version)
    bs = m.build_system
    hash_line = f'hash = {_q(sri_sha256(m.source_sha256))};' if m.source_sha256 else "hash = lib.fakeHash;"
    if not m.source_sha256:
        notes.append("nix: src hash is lib.fakeHash because no source_sha256 was given.")
    fetch = (
        f"fetchurl {{\n    url = {_q(m.url)};\n    {hash_line}\n  }}"
        if m.is_remote
        else f"./{m.source_name}"
    )
    args = ["lib", "stdenv", "fetchurl"]
    extra_attrs: list[str] = []
    builder = "stdenv.mkDerivation"
    if bs == "cmake":
        args.append("cmake")
        extra_attrs.append("  nativeBuildInputs = [ cmake ];")
    elif bs == "python":
        args.append("python3Packages")
        builder = "python3Packages.buildPythonApplication"
        extra_attrs += ['  pyproject = true;', "  build-system = [ python3Packages.setuptools python3Packages.wheel ];"]
    elif bs == "rust":
        args.append("rustPlatform")
        builder = "rustPlatform.buildRustPackage"
        ch = m.nix_hash_extra.get("cargoHash")
        extra_attrs.append(f"  cargoHash = {_q(ch) if ch else 'lib.fakeHash'};")
        if not ch:
            notes.append("nix: cargoHash is lib.fakeHash. Build once, then copy the hash Nix prints into nix_hash_extra.cargoHash.")
    elif bs == "go":
        args.append("buildGoModule")
        builder = "buildGoModule"
        vh = m.nix_hash_extra.get("vendorHash")
        extra_attrs.append(f"  vendorHash = {_q(vh) if vh else 'null'};")
        if not vh:
            notes.append("nix: vendorHash is null, which is right only when the module has no dependencies. Otherwise set nix_hash_extra.vendorHash.")
    elif bs == "node":
        args.append("buildNpmPackage")
        builder = "buildNpmPackage"
        nh = m.nix_hash_extra.get("npmDepsHash")
        extra_attrs.append(f"  npmDepsHash = {_q(nh) if nh else 'lib.fakeHash'};")
        if not nh:
            notes.append("nix: npmDepsHash is lib.fakeHash. Build once, then copy the hash Nix prints into nix_hash_extra.npmDepsHash.")
    elif bs == "make":
        extra_attrs.append('  makeFlags = [ "PREFIX=${placeholder "out"}" ];')
    elif bs == "script":
        lines = ['    runHook preInstall']
        for item in m.install:
            d = item["dest"].replace("/usr", "$out", 1) if item["dest"].startswith("/usr") else "$out" + item["dest"]
            mode = str(item.get("mode", "755" if "/bin/" in item["dest"] else "644")).lstrip("0") or "644"
            lines.append(f'    install -Dm{mode} {item["src"]} {d}')
        lines.append('    runHook postInstall')
        extra_attrs.append("  dontBuild = true;")
        extra_attrs.append("  installPhase = ''\n" + "\n".join(lines) + "\n  '';")
    for a in rdep:
        if a not in args:
            args.append(a)
    for a in bdep:
        if a not in args and a not in ("cmake",):
            args.append(a)
    head = "{ " + ", ".join(dict.fromkeys(args)) + " }:"
    out = [head, "", f"{builder} {{", f"  pname = {_q(m.name)};", f"  version = {_q(ver)};", "", f"  src = {fetch};", ""]
    if rdep:
        out.append("  buildInputs = [ " + " ".join(rdep) + " ];")
    out += extra_attrs
    out += [
        "",
        "  meta = {",
        f"    description = {_q(m.summary)};",
        f"    homepage = {_q(m.homepage)};",
        f"    license = lib.licenses.{lic};",
        f"    mainProgram = {_q((m.binaries or [m.name])[0])};",
        "    platforms = lib.platforms.unix;",
        "  };",
        "}",
        "",
    ]
    return Rendered({"default.nix": "\n".join(out)}, notes)
