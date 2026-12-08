#
# spec file for package cmakeapp
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           cmakeapp
Version:        3.0.1
Release:        1
Summary:        Convert images between formats
License:        MIT
URL:            https://example.org/cmakeapp
Source0:        https://example.org/cmakeapp/archive/3.0.1.tar.gz
BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  zlib-devel

%description
cmakeapp converts raster images between common formats from the command line.

%prep
%autosetup -n %{name}-3.0.1

%build
%cmake
%cmake_build

%install
%cmake_install

%files
%license LICENSE
%doc README.md
%{_bindir}/cmakeapp

%changelog
* Mon Nov 17 2025 Mohamed Salahy <Salahy@tutanota.com> - 3.0.1-1
- Package for this release
