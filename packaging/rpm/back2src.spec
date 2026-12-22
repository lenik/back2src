# Version is injected by packaging/rpm/Makefile via `zfr version`.
# RPM Version cannot contain '-'; use `zfr version -r` (hyphens → '_').
# srcversion is the unsanitized Meson/git version and names the tarball.
%{!?version:%global version 0.0.0}
%{!?srcversion:%global srcversion %{version}}

%global debug_package %{nil}

Name:           back2src
Version:        %{version}
Release:        1%{?dist}
Summary:        Move symlink-bearing directories back into their source directory

License:        AGPL-3.0-or-later
BuildArch:      noarch
URL:            https://github.com/lenik/back2src
Packager:       Lenik (谢继雷) <back2src@bodz.net>
Source0:        %{name}-%{srcversion}.tar.xz

BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3
BuildRequires:  gettext
BuildRequires:  asciidoctor

Requires:       python3

%description
back2src batch-processes directories containing symbolic links: when all
symlinks in a directory point to targets in the same source directory, it
moves the directory into that source directory, removes the symlinks, and
moves/renames the original files into the directory under the symlink names.

%prep
%setup -q -n %{name}-%{srcversion}

%build
meson setup build \
    --prefix=%{_prefix} \
    --bindir=%{_bindir} \
    --datadir=%{_datadir} \
    --mandir=%{_mandir} \
    --sysconfdir=%{_sysconfdir} \
    --localstatedir=%{_localstatedir} \
    --buildtype=plain
meson compile -C build

%install
meson install -C build --destdir=%{buildroot}

%files
%{_bindir}/back2src
%{_datadir}/bash-completion/completions/back2src
%{_mandir}/man1/back2src.1*
%{_mandir}/*/man1/back2src.1*
%{_datadir}/locale/*/LC_MESSAGES/back2src.mo
%{_datadir}/doc/back2src/
%changelog
* Thu Aug 20 2026 Lenik <back2src@bodz.net>
- Align spec with debian/control (Meson, AGPL-3.0-or-later).
- Version comes from `zfr version`, the same method meson.build uses.
