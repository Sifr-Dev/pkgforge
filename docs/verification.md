# Verification

This file says what real tooling accepted, and what did not run. The driver is `verify/run_verification.py`. It generates every target for `examples/greeter`, runs the distribution's own tools on the output, and writes `verify/results.json`.

```
PATH=$HOME/.local/bin:$PATH python3 verify/run_verification.py examples/greeter [target ...]
```

## Results

| Target | Tools and versions | What they accepted | Level |
|---|---|---|---|
| Debian | dpkg-buildpackage 1.22.6, lintian 2.117.0 (Ubuntu 24.04 root filesystem) | Package builds from the generated debian/ directory. lintian pedantic reports no errors or warnings. | Built and linted |
| Ubuntu | dpkg-buildpackage 1.22.6, lintian 2.117.0 (Ubuntu 24.04 root filesystem) | Same as Debian. | Built and linted |
| Arch | pacman 7.1.0 with makepkg 7.1.0, namcap 3.6.0 (Arch root filesystem) | makepkg builds the package. The generated .SRCINFO is byte for byte what `makepkg --printsrcinfo` prints. namcap reports no errors. | Built, one namcap warning |
| Fedora | RPM 6.1.0 (rpmbuild), rpmlint 2.10.0 | rpmbuild -ba builds the binary and source rpm. rpmlint reports no errors or warnings after the filters in `verify/rpmlintrc-fedora`. | Built and linted with filters |
| openSUSE | RPM 6.1.0 (rpmbuild), rpmlint 2.10.0 | Same as Fedora, filters in `verify/rpmlintrc-opensuse`. | Built and linted with filters |
| Alpine | apk-tools 3.0.11, abuild, apkbuild-lint (Alpine 3.25 root filesystem) | apkbuild-lint is clean. abuild checksum leaves my sha512 unchanged. abuild builds and signs the .apk, and apk verify accepts it. | Built, signed and verified |
| Nix | Nix 2.20.6 | nix-instantiate --parse accepts the file. nix-build builds it against nixpkgs. | Built |
| Void | xlint from xtools, XBPS 0.60.7 | xlint reports nothing on the template. | Linted only, xbps-src build not run |
| Gentoo | pkgcheck 0.10.34 | pkgcheck scan of a small overlay with the ebuild, metadata.xml and Manifest reports nothing. | Linted only, no emerge run |
| Homebrew | ruby 4.0.10 (`ruby -c`) | The formula parses. | Syntax only |

## Known gaps, stated plainly

- **Homebrew** is a syntax check. There is no `brew audit` or `brew install` here, so I do not call this target verified.
- **Gentoo and Void** were linted by the distribution's own linters. I did not run `emerge` or `xbps-src`.
- **Fedora and openSUSE** were built with RPM 6.1.0 from conda, not inside a Fedora or openSUSE chroot, because rpm transactions fail in those root filesystems under an unprivileged user namespace. rpmlint ran with filters for checks that depend on the distribution's own configuration. Each filter is commented in the rpmlintrc files. These are build and lint results, not a Koji or OBS build.
- **Debian** is checked with the Ubuntu 24.04 tool versions. Ubuntu and Debian share dpkg and debhelper, but lintian's Debian profile was not run.
- **Arch** keeps one namcap warning. The script has a `/bin/sh` shebang and namcap reports `sh` as an uninstalled library whether or not the PKGBUILD lists it. I left the dependency in and recorded the warning.

## Bugs the real tools found in my generators

Running real tools is what made the output correct. Things I got wrong and fixed after the tools said so: field order in Void templates, a hard-coded version in the Void distfiles line, a missing `vlicense`, RPM paths that followed the build machine's prefix, uncompressed man pages on Alpine, `SRC_URI` renames and a missing licence in the Gentoo overlay, and an unpacked directory name that did not match the translated pre-release version on Arch, Alpine, Void and Fedora.

## Not verified at all

The five example projects for Python, Rust, Go, CMake and Node (`examples/pyapp`, `rustapp`, `goapp`, `cmakeapp`, `nodeapp`) are covered by golden-file tests only. The generated recipes for them were not built, because they have no real upstream tarball.
