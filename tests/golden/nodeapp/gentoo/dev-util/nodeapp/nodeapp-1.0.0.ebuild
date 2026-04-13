# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

DESCRIPTION="Lint markdown tables"
HOMEPAGE="https://example.org/nodeapp"
SRC_URI="https://example.org/nodeapp/archive/v1.0.0.tar.gz -> ${P}.tar.gz"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

BDEPEND="net-libs/nodejs"

src_install() {
	npm install -g --prefix "${ED}/usr" --no-audit --no-fund . || die
}
