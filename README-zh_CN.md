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
- `--rooted` - 配合 `-r` 使用：递归扫描每个子目录，在原目录中按起始目录参数到该子目录的相对路径构造目录结构并移入（例如 `back2src --rooted -r work` 会将 `work/movie-a` 移至 `/data/downloads/work/movie-a`），随后清理空父目录
- `--ignore-broken` - 忽略损坏（悬空）的符号链接，而非视为错误
- `-i`, `--interactive` - 处理每个目录前交互确认
- `-v`, `--verbose` - 输出详细信息（包括跳过的目录和逐个文件移动记录）
- `-q`, `--quiet` - 静默模式，仅输出错误
- `-h`, `--help` - 显示帮助并退出
- `-V`, `--version` - 显示版本信息并退出

> **说明**：当原目录所在文件系统支持硬链接时，允许多个符号链接指向同一个原文件（第一个符号链接位置接收移动后的原文件，其余位置自动创建硬链接）。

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
