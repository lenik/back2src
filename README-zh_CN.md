# back2src

`back2src` 是一个批量处理包含符号链接目录的命令行工具：当一个目录中的所有符号链接都指向**同一个原目录**下的文件时，`back2src` 会把该目录移动回原目录中，删除其中的符号链接，并将原文件按符号链接名重命名后移入该目录。

## 工作机制（可视化演示）

### 处理前（Before）

假设 `/data/downloads/` 下存放着原始下载文件，你在 `/work/` 下通过建目录和符号链接对文件做了重命名整理：

```text
/
├── data/
│   └── downloads/                    # <-- 共同原目录（src_dir）
│       ├── RAW_2026_ep01_1080p.mkv
│       ├── RAW_2026_ep01_chs.srt
│       └── other_file.zip            # （未被引用，保持不动）
└── work/
    ├── movie-a/                      # <-- 目标目录（所有符号链接均指向 /data/downloads）
    │   ├── Movie A.mkv  -> /data/downloads/RAW_2026_ep01_1080p.mkv
    │   ├── Movie A.srt  -> ../../data/downloads/RAW_2026_ep01_chs.srt
    │   └── notes.txt                 # （普通文件，原样保留）
    ├── plain-dir/                    # <-- 无符号链接 -> 跳过
    │   └── readme.txt
    └── mixed-dir/                    # <-- 符号链接指向多个不同原目录 -> 跳过
        ├── a.mkv        -> /data/downloads/other_file.zip
        └── b.mkv        -> /mnt/archive/clip.mkv
```

使用 `ls -la` 查看 `/work/movie-a`：

```text
$ ls -la /work/movie-a
lrwxrwxrwx  Movie A.mkv -> /data/downloads/RAW_2026_ep01_1080p.mkv
lrwxrwxrwx  Movie A.srt -> ../../data/downloads/RAW_2026_ep01_chs.srt
-rw-r--r--  notes.txt
```

### 执行 `back2src`

建议先用 `-n`（`--dry-run`）预览，或加上 `-v`（`--verbose`）查看详细过程：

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

### 处理后（After）

```text
/
├── data/
│   └── downloads/
│       ├── movie-a/                  # <-- 目录已移动到原目录中
│       │   ├── Movie A.mkv           # <-- 原文件已按符号名重命名并移入（变为普通文件）
│       │   ├── Movie A.srt           # <-- 原文件已按符号名重命名并移入（变为普通文件）
│       │   └── notes.txt             # <-- 原普通文件保留
│       └── other_file.zip            # <-- 未引用的文件不受影响
└── work/
    ├── plain-dir/                    # <-- 未变动（已跳过）
    │   └── readme.txt
    └── mixed-dir/                    # <-- 未变动（已跳过）
        ├── a.mkv -> /data/downloads/other_file.zip
        └── b.mkv -> /mnt/archive/clip.mkv
```

使用 `ls -la` 查看 `/data/downloads/movie-a`：

```text
$ ls -la /data/downloads/movie-a
-rw-r--r--  Movie A.mkv
-rw-r--r--  Movie A.srt
-rw-r--r--  notes.txt
```

## 用法与选项

```bash
back2src [OPTION]... DIRS...
```

支持的选项：

- `-n`, `--dry-run` - 仅预览将要执行的操作，不修改文件系统
- `-r`, `--recursive` - 递归扫描目标目录子目录中的符号链接
- `--rooted` - 配合 `-r` 使用：递归扫描每个子目录，在原目录中按起始目录参数到该子目录的相对路径构造目录结构并移入，随后清理空父目录
- `--hardlinks` - 当原目录所在文件系统支持硬链接时，允许多个符号链接指向同一个原文件（通过创建硬链接实现）
- `-s`, `--pin-size SIZE` - 若目录中包含大小 `>= SIZE` 的普通文件，则认为该目录被固定并跳过（默认：`1G`；`0` 表示禁用）
- `--ignore-broken` - 忽略损坏（悬空）的符号链接，而非视为错误
- `-i`, `--interactive` - 处理每个目录前交互确认
- `-v`, `--verbose` - 输出详细信息（包括跳过的目录和逐个文件移动记录）
- `-q`, `--quiet` - 静默模式，仅输出错误
- `-h`, `--help` - 显示帮助并退出
- `-V`, `--version` - 显示版本信息并退出

### 示例：`--rooted -r`（保留相对路径子树并清理空父目录）

处理前：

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

执行：

```bash
back2src --rooted -r work
```

处理后（`work/` 变空后会被自动清理）：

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

### 示例：`--hardlinks`（多个符号链接指向同一个原文件）

默认情况下，若目录内存在多个符号链接指向同一个原文件，会报错跳过。传入 `--hardlinks` 且原目录文件系统支持硬链接时，会自动对后续别名创建硬链接：

```text
# 处理前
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

# 处理后（两个文件共享同一 inode，硬链接数为 2）
$ ls -li /data/src/edition
123456 -rw-r--r-- 2  Alias.mkv
123456 -rw-r--r-- 2  Default.mkv
```

### 示例：`-s` / `--pin-size`（固定包含大文件的目录）

默认阈值 `-s 1G` 下，凡是包含大小 `>= 1G` 的普通（非符号链接）文件的目录会被**固定（pinned）**并跳过。在递归模式（`-r` / `--rooted -r`）下，固定按实际扫描到的各个目录单独判定——起始目录或某个子目录被固定，**不会**阻断其他未固定的子目录：

```text
# 处理前
/data/downloads/
├── raw_a.mkv  (3.5 GB)
└── raw_b.srt  (42 KB)

/work/
├── archive.iso  (2.0 GB 普通文件 -> 仅固定 /work 本身，继续扫描子目录)
├── movie-a/
│   └── Movie A.mkv -> /data/downloads/raw_a.mkv   (符号链接 -> 不触发固定)
└── movie-b/
    ├── Movie B.mkv  (4.2 GB 普通文件 -> 被固定，跳过！)
    └── Movie B.srt -> /data/downloads/raw_b.srt

$ back2src --rooted -r -v /work
skip: /work: pinned (file archive.iso is ... >= 1073741824)
mv /work/movie-a -> /data/downloads/work/movie-a
  rm /data/downloads/work/movie-a/Movie A.mkv
  mv /data/downloads/raw_a.mkv -> /data/downloads/work/movie-a/Movie A.mkv
skip: /work/movie-b: pinned (file Movie B.mkv is ... >= 1073741824)

# 处理后
/data/downloads/
├── work/
│   └── movie-a/
│       └── Movie A.mkv        # <-- 未固定的子目录正常移回
└── raw_b.srt                  # <-- 因 movie-b 被固定而保持不动

/work/
├── archive.iso                # <-- 保持不动
└── movie-b/                   # <-- 被固定并跳过
    ├── Movie B.mkv
    └── Movie B.srt -> /data/downloads/raw_b.srt
```

传入 `-s 0`（`--pin-size 0`）可完全禁用文件大小固定。

## 构建与测试

### 构建依赖（Debian 示例）

```bash
sudo apt install meson ninja-build python3 gettext asciidoctor
```

### 配置与构建

```bash
meson setup /build
ninja -C /build
```

### 运行测试

```bash
meson test -C /build
```

## 安装与打包

```bash
meson install -C /build
```

```bash
dpkg-buildpackage -us -uc
```

## 许可证

Copyright (C) 2026 Lenik <back2src@bodz.net>

采用 **AGPL-3.0-or-later** 许可。  
本项目明确反对 AI 剥削与 AI 霸权，反对无脑 MIT 式许可证和政治愚蠢的 BSD 式许可证。  
完整文本及项目补充条款见 `LICENSE`。
