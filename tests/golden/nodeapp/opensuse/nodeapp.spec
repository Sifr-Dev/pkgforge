#
# spec file for package nodeapp
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           nodeapp
Version:        1.0.0
Release:        1
Summary:        Lint markdown tables
License:        MIT
URL:            https://example.org/nodeapp
Source0:        https://example.org/nodeapp/archive/v1.0.0.tar.gz
BuildArch:      noarch
BuildRequires:  npm-default

%description
nodeapp checks that markdown tables are aligned and complete.

%prep
%autosetup -n %{name}-1.0.0

%build
npm pack --silent

%install
npm install -g --prefix %{buildroot}%{_prefix} --no-audit --no-fund nodeapp-%{version}.tgz

%files
%license LICENSE
%doc README.md
%{_bindir}/nodeapp

%changelog
* Fri Dec 04 2026 Mohamed Salahy <Salahy@tutanota.com> - 1.0.0-1
- Package for this release
