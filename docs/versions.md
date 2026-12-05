# Version translation

One upstream version has to become a different string on each distribution. The part that bites is the pre-release: 1.2.0-rc1 must sort before 1.2.0 everywhere, or users never get the final release as an upgrade.

pkgforge accepts digits and dots, optionally followed by alpha, beta, pre or rc and a number. It rejects anything else instead of guessing.

| Upstream | Debian and Ubuntu | Arch | Fedora and openSUSE (Version, Release) | Gentoo, Alpine, Void | Nix, Homebrew |
|---|---|---|---|---|---|
| 1.2.0 | 1.2.0 | 1.2.0 | 1.2.0, 1 | 1.2.0 | 1.2.0 |
| 1.2.0-rc1 | 1.2.0~rc1 | 1.2.0rc1 | 1.2.0, 0.1.rc1 | 1.2.0_rc1 | 1.2.0-rc1 |

The Debian tilde and the RPM 0.N release are the standard ways to sort before the release. Arch has no tilde, but pacman's vercmp 7.1.0 orders 1.2.0rc1 before 1.2.0, which I checked inside an Arch root filesystem. Debian ordering is fuzz-checked against `dpkg --compare-versions` in `tests/`.

Generated recipes keep the upstream version in the source URL and the unpacked directory name, because those come from the upstream tarball and not from the distribution.
