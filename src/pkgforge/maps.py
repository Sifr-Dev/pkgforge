"""Name translation tables: SPDX licences and logical dependency names per distribution."""

from __future__ import annotations

TARGETS = ("debian", "ubuntu", "arch", "fedora", "opensuse", "alpine", "gentoo", "nix", "void", "homebrew")

# SPDX id -> Gentoo licence name (Gentoo uses its own names), Debian copyright short name
GENTOO_LICENSE = {
    "MIT": "MIT", "Apache-2.0": "Apache-2.0", "BSD-2-Clause": "BSD-2", "BSD-3-Clause": "BSD",
    "GPL-2.0-only": "GPL-2", "GPL-2.0-or-later": "GPL-2+", "GPL-3.0-only": "GPL-3",
    "GPL-3.0-or-later": "GPL-3+", "LGPL-2.1-or-later": "LGPL-2.1+", "LGPL-3.0-or-later": "LGPL-3+",
    "MPL-2.0": "MPL-2.0", "ISC": "ISC", "Unlicense": "Unlicense", "AGPL-3.0-or-later": "AGPL-3+",
}
DEBIAN_LICENSE = {
    "MIT": "Expat", "Apache-2.0": "Apache-2.0", "BSD-2-Clause": "BSD-2-clause", "BSD-3-Clause": "BSD-3-clause",
    "GPL-2.0-only": "GPL-2", "GPL-2.0-or-later": "GPL-2+", "GPL-3.0-only": "GPL-3",
    "GPL-3.0-or-later": "GPL-3+", "LGPL-2.1-or-later": "LGPL-2.1+", "LGPL-3.0-or-later": "LGPL-3+",
    "MPL-2.0": "MPL-2.0", "ISC": "ISC", "Unlicense": "public-domain", "AGPL-3.0-or-later": "AGPL-3+",
}
NIX_LICENSE = {
    "MIT": "mit", "Apache-2.0": "asl20", "BSD-2-Clause": "bsd2", "BSD-3-Clause": "bsd3",
    "GPL-2.0-only": "gpl2Only", "GPL-2.0-or-later": "gpl2Plus", "GPL-3.0-only": "gpl3Only",
    "GPL-3.0-or-later": "gpl3Plus", "LGPL-2.1-or-later": "lgpl21Plus", "LGPL-3.0-or-later": "lgpl3Plus",
    "MPL-2.0": "mpl20", "ISC": "isc", "Unlicense": "unlicense", "AGPL-3.0-or-later": "agpl3Plus",
}
ARCH_LICENSE_SPDX = True  # Arch accepts SPDX identifiers directly

# logical name -> per-target package names (list). "-" means not needed on that target.
_DEPS: dict[str, dict[str, list[str]]] = {
    "sh": {"debian": [], "arch": ["sh"], "fedora": [], "opensuse": [], "alpine": [], "gentoo": [], "nix": [], "void": [], "homebrew": []},
    "python3": {"debian": ["python3"], "arch": ["python"], "fedora": ["python3"], "opensuse": ["python3"], "alpine": ["python3"], "gentoo": ["dev-lang/python"], "nix": ["python3"], "void": ["python3"], "homebrew": ["python@3.12"]},
    "openssl": {"debian": ["libssl-dev"], "arch": ["openssl"], "fedora": ["openssl-devel"], "opensuse": ["libopenssl-devel"], "alpine": ["openssl-dev"], "gentoo": ["dev-libs/openssl"], "nix": ["openssl"], "void": ["openssl-devel"], "homebrew": ["openssl@3"]},
    "zlib": {"debian": ["zlib1g-dev"], "arch": ["zlib"], "fedora": ["zlib-devel"], "opensuse": ["zlib-devel"], "alpine": ["zlib-dev"], "gentoo": ["sys-libs/zlib"], "nix": ["zlib"], "void": ["zlib-devel"], "homebrew": ["zlib"]},
    "libcurl": {"debian": ["libcurl4-openssl-dev"], "arch": ["curl"], "fedora": ["libcurl-devel"], "opensuse": ["libcurl-devel"], "alpine": ["curl-dev"], "gentoo": ["net-misc/curl"], "nix": ["curl"], "void": ["libcurl-devel"], "homebrew": ["curl"]},
    "sqlite": {"debian": ["libsqlite3-dev"], "arch": ["sqlite"], "fedora": ["sqlite-devel"], "opensuse": ["sqlite3-devel"], "alpine": ["sqlite-dev"], "gentoo": ["dev-db/sqlite"], "nix": ["sqlite"], "void": ["sqlite-devel"], "homebrew": ["sqlite"]},
    "git": {"debian": ["git"], "arch": ["git"], "fedora": ["git"], "opensuse": ["git"], "alpine": ["git"], "gentoo": ["dev-vcs/git"], "nix": ["git"], "void": ["git"], "homebrew": ["git"]},
    "ncurses": {"debian": ["libncurses-dev"], "arch": ["ncurses"], "fedora": ["ncurses-devel"], "opensuse": ["ncurses-devel"], "alpine": ["ncurses-dev"], "gentoo": ["sys-libs/ncurses"], "nix": ["ncurses"], "void": ["ncurses-devel"], "homebrew": ["ncurses"]},
    "pkgconf": {"debian": ["pkg-config"], "arch": ["pkgconf"], "fedora": ["pkgconf-pkg-config"], "opensuse": ["pkg-config"], "alpine": ["pkgconf"], "gentoo": ["dev-util/pkgconf"], "nix": ["pkg-config"], "void": ["pkg-config"], "homebrew": ["pkgconf"]},
}
# Build tooling needed by each build system, per target.
_BUILD_TOOLS: dict[str, dict[str, list[str]]] = {
    "make": {"debian": ["build-essential"], "arch": ["make", "gcc"], "fedora": ["make", "gcc"], "opensuse": ["make", "gcc"], "alpine": ["make", "gcc", "musl-dev"], "gentoo": [], "nix": [], "void": ["make", "gcc"], "homebrew": []},
    "cmake": {"debian": ["cmake", "build-essential"], "arch": ["cmake", "gcc"], "fedora": ["cmake", "gcc-c++"], "opensuse": ["cmake", "gcc-c++"], "alpine": ["cmake", "samurai", "gcc", "g++", "musl-dev"], "gentoo": ["dev-build/cmake"], "nix": ["cmake"], "void": ["cmake", "gcc"], "homebrew": ["cmake"]},
    "python": {"debian": ["python3-all", "pybuild-plugin-pyproject", "python3-setuptools", "python3-wheel"], "arch": ["python-build", "python-installer", "python-setuptools", "python-wheel"], "fedora": ["python3-devel", "pyproject-rpm-macros", "python3-setuptools", "python3-wheel"], "opensuse": ["python3-devel", "python3-pip", "python3-setuptools", "python3-wheel"], "alpine": ["py3-build", "py3-installer", "py3-setuptools", "py3-wheel"], "gentoo": [], "nix": [], "void": ["python3-setuptools", "python3-wheel", "python3-pip"], "homebrew": []},
    "rust": {"debian": ["cargo", "rustc"], "arch": ["cargo"], "fedora": ["cargo", "rust"], "opensuse": ["cargo", "rust"], "alpine": ["cargo"], "gentoo": ["virtual/rust"], "nix": [], "void": ["cargo"], "homebrew": ["rust"]},
    "go": {"debian": ["golang-go"], "arch": ["go"], "fedora": ["golang"], "opensuse": ["go"], "alpine": ["go"], "gentoo": ["dev-lang/go"], "nix": [], "void": ["go"], "homebrew": ["go"]},
    "node": {"debian": ["nodejs", "npm"], "arch": ["npm"], "fedora": ["nodejs-npm"], "opensuse": ["npm-default"], "alpine": ["npm"], "gentoo": ["net-libs/nodejs"], "nix": [], "void": ["nodejs"], "homebrew": ["node"]},
    "script": {"debian": [], "arch": [], "fedora": [], "opensuse": [], "alpine": [], "gentoo": [], "nix": [], "void": [], "homebrew": []},
}


def _target_key(target: str) -> str:
    return "debian" if target == "ubuntu" else target


def map_deps(logical: list[str], target: str) -> tuple[list[str], list[str]]:
    """Return (mapped names, unknown logical names passed through unchanged)."""
    key = _target_key(target)
    out: list[str] = []
    unknown: list[str] = []
    for name in logical:
        table = _DEPS.get(name)
        if table is None:
            out.append(name)
            unknown.append(name)
        else:
            out.extend(table.get(key, []))
    return list(dict.fromkeys(out)), unknown


def build_tools(build_system: str, target: str) -> list[str]:
    return list(_BUILD_TOOLS[build_system].get(_target_key(target), []))


def known_logical() -> list[str]:
    return sorted(_DEPS)
