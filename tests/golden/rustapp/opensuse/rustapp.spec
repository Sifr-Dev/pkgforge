#
# spec file for package rustapp
#
# Copyright (c) 2026 Mohamed Salahy
#

Name:           rustapp
Version:        0.3.0
Release:        0.1.rc1
Summary:        Find duplicate files
License:        MIT
URL:            https://example.org/rustapp
Source0:        https://example.org/rustapp/archive/v0.3.0-rc1.tar.gz
BuildRequires:  cargo
BuildRequires:  rust

%description
rustapp walks a directory tree and reports files with identical content.

%prep
%autosetup -n %{name}-0.3.0-rc1

%build
cargo build --release --locked

%install
install -Dm755 target/release/rustapp %{buildroot}%{_bindir}/rustapp

%files
%license LICENSE
%doc README.md
%{_bindir}/rustapp

%changelog
* Mon Nov 17 2025 Mohamed Salahy <Salahy@tutanota.com> - 0.3.0-0.1.rc1
- Package for this release
