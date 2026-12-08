#
# spec file for package pyapp
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           pyapp
Version:        2.1.0
Release:        1
Summary:        Count words in text files
License:        MIT
URL:            https://example.org/pyapp
Source0:        https://example.org/pyapp/releases/pyapp-2.1.0.tar.gz
BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  python3-pip
BuildRequires:  python3-setuptools
BuildRequires:  python3-wheel

%description
pyapp counts words, lines and characters in text files and prints a table.

%prep
%autosetup -n %{name}-2.1.0

%build
%pyproject_wheel

%install
%pyproject_install

%files
%license LICENSE
%doc README.md
%{python3_sitelib}/*
%{_bindir}/pyapp

%changelog
* Mon Nov 17 2025 Mohamed Salahy <Salahy@tutanota.com> - 2.1.0-1
- Package for this release
