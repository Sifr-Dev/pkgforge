# pkgforge

English | [العربية](README.ar.md)

I wanted to package my own tools for more than one distribution without learning ten packaging formats from scratch each time. pkgforge reads one small JSON manifest and writes the native recipe for ten targets: Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine, Gentoo, Nix, Void and Homebrew. It also has its own reader, builder and linter for `.deb` files, written from the format description with no dependency on dpkg.

It is plain Python 3.10 with the standard library only.

## What was checked, and what was not

I ran the distributions' own tools on the generated output. The full table with tool names and versions is in [docs/verification.md](docs/verification.md). The short version:

| Target | Real tooling | Level |
|---|---|---|
| Debian, Ubuntu | dpkg-buildpackage 1.22.6, lintian 2.117.0 | Built and linted |
| Arch | makepkg 7.1.0, namcap 3.6.0 | Built, .SRCINFO matches makepkg, one namcap warning |
| Fedora, openSUSE | RPM 6.1.0, rpmlint 2.10.0 | Built and linted, with documented filters |
| Alpine | abuild, apk-tools 3.0.11, apkbuild-lint | Built, signed and verified |
| Nix | Nix 2.20.6 | Built with nix-build |
| Void | xlint (xtools) | Linted only |
| Gentoo | pkgcheck 0.10.34 | Linted only |
| Homebrew | ruby -c | Syntax only |

Homebrew is not verified beyond syntax. Gentoo and Void were linted, not built. Fedora and openSUSE were built with RPM from conda, not in a distribution chroot. The details and every filter are in the verification doc.

## Install

```
pip install .
```

## Use

```
pkgforge init                       # write a starting pkgforge.json from the project files
pkgforge check                      # validate the manifest
pkgforge generate --source-dir .    # tarball, checksums and recipes for all ten targets
pkgforge generate -t arch nix -o out
pkgforge source -o dist             # only the reproducible source tarball
pkgforge deb inspect hello.deb      # the .deb tools: build, inspect, lint, verify, vercmp
```

A manifest for a small shell tool:

```json
{
  "name": "greeter",
  "version": "1.0.0",
  "summary": "Print a greeting in English or Arabic",
  "description": "greeter prints a short greeting in English or Arabic.",
  "license": "MIT",
  "homepage": "https://example.org/greeter",
  "maintainer": "Mohamed Salahy <Salahy@tutanota.com>",
  "build_system": "make",
  "noarch": true,
  "binaries": ["greet"],
  "requires": ["sh"],
  "test_command": "make test"
}
```

Supported build systems are make, cmake, python, rust, go, node and script. Dependencies use logical names such as `openssl` or `zlib`, and pkgforge maps them to each distribution's package name. A name it does not know is passed through and reported, and you can override it per target with `overrides`.

## Things it handles that are easy to get wrong

- Pre-release versions. 1.2.0-rc1 becomes 1.2.0~rc1 on Debian, 1.2.0 with release 0.1.rc1 on RPM, and 1.2.0_rc1 on Gentoo, Alpine and Void, so the release always sorts after the candidate. See [docs/versions.md](docs/versions.md).
- Reproducible source tarballs. The same tree gives the same bytes, so the checksums in every recipe stay stable.
- SPDX licences mapped to the Gentoo, Debian and Nix names.
- Honest notes. When a checksum is a placeholder or a dependency name is unknown, generation says so.

## Tests

```
cd tests && PYTHONPATH=../src python3 -m unittest discover
```

67 tests. They include golden files for six example projects across all ten targets, and a fuzz comparison of the Debian version ordering against `dpkg --compare-versions` when dpkg is present. To refresh the golden files after a deliberate change, run with `PKGFORGE_UPDATE_GOLDEN=1`.

## Layout

```
src/pkgforge/       manifest, maps, versions, source, detect, cli, targets/
src/pkgforge/deb/   ar, control, version, build, inspect, lint, verify
examples/           greeter (verified) and five generation-only projects
verify/             the verification driver, results.json and rpmlint filters
docs/               verification and version notes
```

## Continuous integration

`.github/workflows/ci.yml` holds three jobs: the unit and golden tests on Python 3.10 and 3.12, a Debian build with `dpkg-buildpackage` and `lintian`, and an Arch build with `makepkg` inside `archlinux:base-devel`.

These jobs have not been run on GitHub Actions. I ran the same steps myself, in clean distribution root filesystems under bubblewrap:

| Job | Environment | Result |
|---|---|---|
| test | Ubuntu 24.04, Python 3.12.3 | 67 tests, OK |
| debian | Ubuntu 24.04, dpkg-buildpackage, Lintian 2.117.0ubuntu1.6 | `greeter_1.0.0-0ubuntu1_all.deb` built, `lintian --pedantic` produced no tags |
| arch | archlinux base-devel, makepkg 7.1.0 | `.SRCINFO` matched `makepkg --printsrcinfo`, `greeter-1.0.0-1-any.pkg.tar.zst` built |

The Python 3.10 half of the test matrix was not reproduced in a container. The exact commands and the captured output are in [docs/ci-local.md](docs/ci-local.md).

## Licence

MIT. Mohamed Salahy.
