project(
    'back2src',
    version: run_command(
        'sh',
        '-c', '''
        v=$(
            command -v zfr >/dev/null 2>&1 && zfr version 2>/dev/null || true
        )
        if [ -z "$v" ] && [ -f VERSION ]; then
            v=$(head -n1 VERSION | tr -d '\r')
            v=${v#v}
        fi
        if [ -z "$v" ]; then
            v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY
        fi
        printf '%s' "$v"
        ''',
        check: false,
    ).stdout().strip(),
    license: 'AGPL-3.0-or-later',
)

project_author = 'Lenik'
project_email = 'back2src@bodz.net'
project_year = 2026

py = import('python').find_installation('python3')
fs = import('fs')
asciidoctor = find_program('asciidoctor', required: true)

prefix = get_option('prefix')
bindir = prefix / get_option('bindir')
datadir = prefix / get_option('datadir')
localedir = prefix / get_option('localedir')
mandir = prefix / get_option('mandir')
pkgdocdir = datadir / 'doc' / meson.project_name()

subdir('po')

ize_cfg = configuration_data()
ize_cfg.set('PACKAGE', meson.project_name())
ize_cfg.set('VERSION', meson.project_version())
ize_cfg.set('PREFIX', get_option('prefix'))
ize_cfg.set('BINDIR', bindir)
ize_cfg.set('DATADIR', datadir)
ize_cfg.set('LIBDIR', prefix / get_option('libdir'))
ize_cfg.set('LIBEXECDIR', prefix / get_option('libexecdir'))
ize_cfg.set('SBINDIR', prefix / get_option('sbindir'))
ize_cfg.set('LOCALEDIR', prefix / get_option('localedir'))

back2src_py = configure_file(
    input: 'src/back2src.py.in',
    output: 'back2src.py',
    configuration: ize_cfg,
)

back2src_exe = custom_target(
    'back2src',
    input: back2src_py,
    output: 'back2src',
    command: [
        py,
        '-c',
        'import os, shutil, sys; shutil.copyfile(sys.argv[1], sys.argv[2]); os.chmod(sys.argv[2], 0o755)',
        '@INPUT@',
        '@OUTPUT@',
    ],
    build_by_default: true,
    install: true,
    install_dir: bindir,
)

install_data(
    'back2src.bash',
    install_dir: datadir / 'bash-completion' / 'completions',
    rename: 'back2src',
)

install_data(
    [
        'LICENSE',
        'README.md',
        'README-zh_CN.md',
    ],
    install_dir: pkgdocdir,
)

custom_target(
    'back2src-man',
    input: 'man/back2src.adoc',
    output: 'back2src.1',
    command: [
        asciidoctor,
        '-b', 'manpage',
        '-a', 'project-version=' + meson.project_version(),
        '-a', 'project-year=@0@'.format(project_year),
        '-a', 'project-author=' + project_author,
        '-a', 'project-email=' + project_email,
        '-o', '@OUTPUT@',
        '@INPUT@',
    ],
    build_by_default: true,
    install: true,
    install_dir: mandir / 'man1',
)

foreach man_lang : ['ar', 'de', 'es', 'fr', 'it', 'ja', 'ko', 'zh_CN']
    custom_target(
        'back2src-man-' + man_lang,
        input: 'man' / man_lang / 'back2src.adoc',
        output: 'back2src.' + man_lang + '.1',
        command: [
            asciidoctor,
            '-b', 'manpage',
            '-a', 'project-version=' + meson.project_version(),
            '-a', 'project-year=@0@'.format(project_year),
            '-a', 'project-author=' + project_author,
            '-a', 'project-email=' + project_email,
            '-o', '@OUTPUT@',
            '@INPUT@',
        ],
        build_by_default: true,
        install: false,
    )
endforeach

meson.add_install_script(
    find_program('sh'),
    '-c',
    'build="$0"; mandir="$1"; base="${MESON_INSTALL_DESTDIR_PREFIX:-${DESTDIR:-}${MESON_INSTALL_PREFIX:-}}"; for lang in ar de es fr it ja ko zh_CN; do src="$build/back2src.$lang.1"; [ -f "$src" ] || continue; dest="$base/$mandir/$lang/man1/back2src.1"; mkdir -p "$(dirname "$dest")"; install -m644 "$src" "$dest"; done',
    meson.project_build_root(),
    get_option('mandir'),
)

test(
    'python-unit',
    py,
    args: ['-m', 'unittest', 'discover', '-s', (meson.project_source_root() / 'tests'), '-p', 'test_*.py'],
    env: [
        'PYTHONPATH=' + meson.project_build_root() + ':' + (meson.project_source_root() / 'src'),
        'BACK2SRC_LOCALEDIR=' + (meson.project_build_root() / 'po'),
    ],
)

run_target(
    'posync',
    command: [
        find_program('zfr'),
        'translate',
        '--sync',
        '-C', meson.project_source_root(),
    ],
)

run_target(
    'look',
    command: [
        find_program('zfr'),
        'build',
        '--look',
        '-C', meson.project_source_root(),
        '-b', meson.project_build_root(),
    ],
)

run_target(
    'install-symlinks',
    command: [
        'bash',
        meson.project_source_root() / 'scripts' / 'install-symlinks.sh',
        meson.project_source_root(),
        meson.project_build_root(),
    ],
)

run_target(
    'uninstall-symlinks',
    command: [
        'bash',
        meson.project_source_root() / 'scripts' / 'uninstall-symlinks.sh',
        meson.project_source_root(),
        meson.project_build_root(),
    ],
)
