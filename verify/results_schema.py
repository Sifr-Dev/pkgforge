"""Shared shape for verify/results.json and the update gate.

The verification driver writes `_meta` alongside the per-target results. The
update gate compares `_meta.input_sha256` with the current example source and
checks that every target still has the checks the documentation promises. Keep
this file and the tables in docs/verification.md in sync.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

SCHEMA_VERSION = 1
GENERATOR = "verify/run_verification.py"
DEFAULT_EXAMPLE = "examples/greeter"

# The ten targets, in the order docs/verification.md lists them.
EXPECTED_CHECKS: dict[str, tuple[str, ...]] = {
    "debian": (
        "dpkg-buildpackage builds the .deb from the generated debian/ directory",
        "lintian reports no errors",
        "lintian reports no warnings",
    ),
    "ubuntu": (
        "dpkg-buildpackage builds the .deb from the generated debian/ directory",
        "lintian reports no errors",
        "lintian reports no warnings",
    ),
    "arch": (
        "makepkg builds the package",
        ".SRCINFO equals 'makepkg --printsrcinfo'",
        "namcap reports no errors or warnings",
        "namcap reports no errors",
    ),
    "fedora": (
        "rpmbuild -ba builds the binary and source rpm",
        "rpmlint reports no errors",
        "rpmlint reports no warnings",
    ),
    "opensuse": (
        "rpmbuild -ba builds the binary and source rpm",
        "rpmlint reports no errors",
        "rpmlint reports no warnings",
    ),
    "alpine": (
        "apkbuild-lint reports nothing",
        "abuild checksum leaves our sha512sums unchanged",
        "abuild builds and signs the .apk",
        "apk verify accepts the signed package",
        "the apk ships usr/bin/greet",
    ),
    "nix": (
        "nix-instantiate --parse accepts default.nix",
        "nix-build builds the derivation against nixpkgs",
    ),
    "void": ("xlint reports nothing",),
    "gentoo": ("pkgcheck scan reports no errors",),
    "homebrew": ("formula parses as Ruby",),
}

TOTAL_CHECKS = sum(len(v) for v in EXPECTED_CHECKS.values())

# Checks that are expected not to pass, with the reason printed on every gate
# run. Both are documented in docs/verification.md. This is not a general
# allowlist: any other non-pass is a failure.
KNOWN_NON_PASSES: dict[tuple[str, str], str] = {
    ("arch", "namcap reports no errors or warnings"): (
        "known warning: namcap reports 'sh' as an uninstalled library for "
        "usr/bin/greet; docs/verification.md records it"
    ),
    ("nix", "nix-build builds the derivation against nixpkgs"): (
        "blocked: nix-build could not fetch/build the local tarball under the "
        "sandbox/trusted-user policy; docs/verification.md records it"
    ),
}


def example_fingerprint(root: Path, example: str = DEFAULT_EXAMPLE) -> str:
    """SHA-256 over the manifest and every file in the example directory."""
    base = Path(root) / example
    if not base.is_dir():
        raise FileNotFoundError(f"example directory not found: {base}")
    digest = hashlib.sha256()
    digest.update(b"pkgforge-verification-input-v1\0")
    files = sorted(
        p for p in base.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )
    for path in files:
        try:
            rel = path.resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            rel = path.relative_to(base).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def build_meta(root: Path, example: str, results: dict[str, dict]) -> dict:
    """The `_meta` block written by the driver and checked by the gate."""
    return {
        "schema": SCHEMA_VERSION,
        "generator": GENERATOR,
        "example": example,
        "input_sha256": example_fingerprint(root, example),
        "target_count": len(results),
        "check_count": sum(len(v.get("checks", [])) for v in results.values()),
    }
