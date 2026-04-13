#
# spec file for package goapp
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           goapp
Version:        1.4.2
Release:        1
Summary:        Tail log files over HTTP
License:        MIT
URL:            https://example.org/goapp
Source0:        https://example.org/goapp/archive/v1.4.2.tar.gz
BuildRequires:  go

%description
goapp serves the tail of a log file over HTTP for quick checks.

%prep
%autosetup -n %{name}-1.4.2

%build
go build -trimpath -o goapp .

%install
install -Dm755 goapp %{buildroot}%{_bindir}/goapp

%files
%license LICENSE
%doc README.md
%{_bindir}/goapp

%changelog
* Fri Dec 04 2026 Mohamed Salahy <Salahy@tutanota.com> - 1.4.2-1
- Package for this release
