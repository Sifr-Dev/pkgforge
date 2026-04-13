# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

inherit cmake

DESCRIPTION="Convert images between formats"
HOMEPAGE="https://example.org/cmakeapp"
SRC_URI="https://example.org/cmakeapp/archive/3.0.1.tar.gz -> ${P}.tar.gz"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

BDEPEND="dev-build/cmake
	sys-libs/zlib"

