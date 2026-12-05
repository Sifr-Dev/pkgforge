# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

inherit cargo

DESCRIPTION="Find duplicate files"
HOMEPAGE="https://example.org/rustapp"
SRC_URI="https://example.org/rustapp/archive/v0.3.0-rc1.tar.gz -> ${P}.tar.gz"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

BDEPEND="virtual/rust"

src_install() {
	cargo_src_install
}
