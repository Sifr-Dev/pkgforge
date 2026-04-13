#
# spec file for package greeter
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           greeter
Version:        1.0.0
Release:        1
Summary:        Print a greeting in English or Arabic
License:        MIT
URL:            https://example.org/greeter
Source0:        greeter-1.0.0.tar.gz
BuildArch:      noarch
BuildRequires:  make
BuildRequires:  gcc

%description
greeter prints a short greeting in English or Arabic. It is a single shell
script with a Makefile and a manual page, and it serves as the test project
for this packager.

%prep
%autosetup -n %{name}-1.0.0

%build
%make_build

%install
%make_install PREFIX=%{_prefix}

%check
make test

%files
%license LICENSE
%doc README.md
%{_bindir}/greet
%{_mandir}/man1/greet.1*

%changelog
* Fri Dec 04 2026 Mohamed Salahy <Salahy@tutanota.com> - 1.0.0-1
- Package for this release
