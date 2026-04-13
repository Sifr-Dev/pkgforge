# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

inherit go-module

DESCRIPTION="Tail log files over HTTP"
HOMEPAGE="https://example.org/goapp"
SRC_URI="https://example.org/goapp/archive/v1.4.2.tar.gz -> ${P}.tar.gz"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

BDEPEND="dev-lang/go"

src_compile() {
	ego build -o goapp .
}

src_install() {
	dobin goapp
}
