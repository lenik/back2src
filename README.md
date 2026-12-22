# back2src

`back2src` is a CLI utility for batch-processing directories that contain symbolic links: when all symlinks in a directory point to files in the **same source directory**, `back2src` moves the directory back into that source directory, removes the symlinks, and moves + renames the original files into the directory under the symlink names.

## How it works (Visual Walkthrough)

### Before

Suppose you have raw downloaded files in `/data/downloads/` and organized them in `/work/` using directories with nicely named symlinks:

```text
/
├── data/
│   └── downloads/                    # <-- Common source directory (src_dir)
│       ├── RAW_2026_ep01_1080p.mkv
│       ├── RAW_2026_ep01_chs.srt
│       └── other_file.zip            # (not referenced; stays untouched)
└── work/
    ├── movie-a/                      # <-- Target directory (all symlinks -> /data/downloads)
    │   ├── Movie A.mkv  -> /data/downloads/RAW_2026_ep01_1080p.mkv
    │   ├── Movie A.srt  -> ../../data/downloads/RAW_2026_ep01_chs.srt
    │   └── notes.txt                 # (regular file; preserved)
    ├── plain-dir/                    # <-- No symlinks -> SKIPPED
    │   └── readme.txt
    └── mixed-dir/                    # <-- Symlinks point to 2 different dirs -> SKIPPED
        ├── a.mkv        -> /data/downloads/other_file.zip
        └── b.mkv        -> /mnt/archive/clip.mkv
```

Inspecting `/work/movie-a` with `ls -la`:

```text
$ ls -la /work/movie-a
lrwxrwxrwx  Movie A.mkv -> /data/downloads/RAW_2026_ep01_1080p.mkv
lrwxrwxrwx  Movie A.srt -> ../../data/downloads/RAW_2026_ep01_chs.srt
-rw-r--r--  notes.txt
```

### Run `back2src`

Preview first with `-n` (`--dry-run`), or run with `-v` (`--verbose`):

```bash
back2src -v /work/movie-a /work/plain-dir /work/mixed-dir
```

```text
mv /work/movie-a -> /data/downloads/movie-a
  rm /data/downloads/movie-a/Movie A.mkv
  mv /data/downloads/RAW_2026_ep01_1080p.mkv -> /data/downloads/movie-a/Movie A.mkv
  rm /data/downloads/movie-a/Movie A.srt
  mv /data/downloads/RAW_2026_ep01_chs.srt -> /data/downloads/movie-a/Movie A.srt
skip: /work/plain-dir: no symlinks found
skip: /work/mixed-dir: symlinks point to multiple source directories: /data/downloads, /mnt/archive
```

### After

```text
/
├── data/
│   └── downloads/
│       ├── movie-a/                  # <-- Directory moved into source directory
│       │   ├── Movie A.mkv           # <-- Original file moved & renamed (no longer a symlink)
│       │   ├── Movie A.srt           # <-- Original file moved & renamed (no longer a symlink)
│       │   └── notes.txt             # <-- Regular file preserved
│       └── other_file.zip            # <-- Unreferenced file untouched
└── work/
    ├── plain-dir/                    # <-- Untouched (skipped)
    │   └── readme.txt
    └── mixed-dir/                    # <-- Untouched (skipped)
        ├── a.mkv -> /data/downloads/other_file.zip
        └── b.mkv -> /mnt/archive/clip.mkv
```

Inspecting `/data/downloads/movie-a` with `ls -la`:

```text
$ ls -la /data/downloads/movie-a
-rw-r--r--  Movie A.mkv
-rw-r--r--  Movie A.srt
-rw-r--r--  notes.txt
```

## Usage

```bash
back2src [OPTION]... DIRS...
```

Supported options:

- `-n`, `--dry-run` - Show what would be done without making any changes
- `-r`, `--recursive` - Also scan symlinks inside subdirectories of each target directory
- `--rooted` - With `-r`, recursively process matching subdirectories while preserving their relative path from each `DIR` inside the source directory, and prune empty parent directories
- `--hardlinks` - Allow multiple symlinks pointing to the same source file by creating hard links (when supported by the source filesystem)
- `-s`, `--pin-size SIZE` - Pin and skip a directory if it contains a regular file of size `>= SIZE` (default: `1G`; `0` disables pinning)
- `--ignore-broken` - Ignore broken symlinks instead of treating them as errors
- `-i`, `--interactive` - Prompt before processing each directory
- `-v`, `--verbose` - Print detailed output, including skipped directories and file moves
- `-q`, `--quiet` - Suppress non-error output
- `-h`, `--help` - Display help and exit
- `-V`, `--version` - Output version information and exit

### Example: `--rooted -r` (preserve subtree & prune empty parents)

Before:

```text
/
├── data/
│   ├── downloads/
│   │   ├── raw_m.mkv
│   │   └── raw_m.srt
│   └── tv/
│       └── ep01.mkv
└── work/
    ├── movie-a/
    │   ├── Movie A.mkv     -> /data/downloads/raw_m.mkv
    │   └── subs/
    │       └── Movie A.srt -> /data/downloads/raw_m.srt
    └── series/
        └── s01/
            └── E01.mkv     -> /data/tv/ep01.mkv
```

Run:

```bash
back2src --rooted -r work
```

After (`work/` becomes empty and is pruned automatically):

```text
/
└── data/
    ├── downloads/
    │   └── work/
    │       └── movie-a/
    │           ├── Movie A.mkv
    │           └── subs/
    │               └── Movie A.srt
    └── tv/
        └── work/
            └── series/
                └── s01/
                    └── E01.mkv
```

### Example: `--hardlinks` (multiple symlinks to the same file)

By default, multiple symlinks pointing to the same source file are rejected. Pass `--hardlinks` to allow them when the source filesystem supports hard links:

```text
# Before
/data/src/raw.mkv
/work/edition/
├── Default.mkv  -> /data/src/raw.mkv
└── Alias.mkv    -> /data/src/raw.mkv

$ back2src --hardlinks -v /work/edition
mv /work/edition -> /data/src/edition
  rm /data/src/edition/Alias.mkv
  mv /data/src/raw.mkv -> /data/src/edition/Alias.mkv
  rm /data/src/edition/Default.mkv
  ln /data/src/edition/Alias.mkv -> /data/src/edition/Default.mkv

# After (both entries share the same inode, nlink=2)
$ ls -li /data/src/edition
123456 -rw-r--r-- 2  Alias.mkv
123456 -rw-r--r-- 2  Default.mkv
```

### Example: `-s` / `--pin-size` (pin directories containing large regular files)

By default (`-s 1G`), any directory containing a regular (non-symlink) file `>= 1G` is **pinned** and skipped. In recursive mode (`-r` / `--rooted -r`), pinning applies to each scanned directory individually — a pinned directory (or large file in the root argument) does **not** block unpinned subdirectories:

```text
# Before
/data/downloads/
├── raw_a.mkv  (3.5 GB)
└── raw_b.srt  (42 KB)

/work/
├── archive.iso  (2.0 GB real file -> pins /work itself, not its children)
├── movie-a/
│   └── Movie A.mkv -> /data/downloads/raw_a.mkv   (symlink -> NOT pinned)
└── movie-b/
    ├── Movie B.mkv  (4.2 GB real file -> PINNED!)
    └── Movie B.srt -> /data/downloads/raw_b.srt

$ back2src --rooted -r -v /work
skip: /work: pinned (file archive.iso is ... >= 1073741824)
mv /work/movie-a -> /data/downloads/work/movie-a
  rm /data/downloads/work/movie-a/Movie A.mkv
  mv /data/downloads/raw_a.mkv -> /data/downloads/work/movie-a/Movie A.mkv
skip: /work/movie-b: pinned (file Movie B.mkv is ... >= 1073741824)

# After
/data/downloads/
├── work/
│   └── movie-a/
│       └── Movie A.mkv        # <-- Unpinned subdir moved normally
└── raw_b.srt                  # <-- Untouched because movie-b was pinned

/work/
├── archive.iso                # <-- Untouched
└── movie-b/                   # <-- Pinned & skipped
    ├── Movie B.mkv
    └── Movie B.srt -> /data/downloads/raw_b.srt
```

Pass `-s 0` (`--pin-size 0`) to disable pinning completely.

## Build and test

### Build dependencies (Debian example)

```bash
sudo apt install meson ninja-build python3 gettext asciidoctor
```

### Configure and build

```bash
meson setup /build
ninja -C /build
```

### Run tests

```bash
meson test -C /build
```

## Install / Debian package

```bash
meson install -C /build
```

```bash
dpkg-buildpackage -us -uc
```

## License

Copyright (C) 2026 Lenik <back2src@bodz.net>

Licensed under **AGPL-3.0-or-later**.  
This project explicitly opposes AI exploitation and AI hegemony, and rejects
mindless MIT-style licensing and politically naive BSD-style licensing.  
See `LICENSE` for the full text and supplemental project terms.
