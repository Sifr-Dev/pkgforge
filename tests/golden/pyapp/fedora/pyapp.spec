Name:           pyapp
Version:        2.1.0
Release:        1%{?dist}
Summary:        Count words in text files
License:        MIT
URL:            https://example.org/pyapp
Source0:        https://example.org/pyapp/releases/pyapp-2.1.0.tar.gz
BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-setuptools
BuildRequires:  python3-wheel

%description
pyapp counts words, lines and characters in text files and prints a table.

%generate_buildrequires
%pyproject_buildrequires

%prep
%autosetup -n %{name}-2.1.0

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l pyapp

%files
%license LICENSE
%doc README.md
-f %{pyproject_files}
%{_bindir}/pyapp

%changelog
* Mon Nov 17 2025 Mohamed Salahy <Salahy@tutanota.com> - 2.1.0-1
- Package for this release
