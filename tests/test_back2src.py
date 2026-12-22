from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

import back2src


class Back2SrcTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_basic_single_and_multiple_symlinks(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig1.txt").write_text("hello 1")
        (src / "orig2.txt").write_text("hello 2")
        (src / "unrelated.txt").write_text("stay here")

        work = self.root / "work" / "bundle"
        work.mkdir(parents=True)
        (work / "renamed1.txt").symlink_to(src / "orig1.txt")
        rel_target = os.path.relpath(src / "orig2.txt", work)
        (work / "renamed2.txt").symlink_to(rel_target)
        (work / "extra.txt").write_text("regular file")

        rc = back2src.main([str(work)])
        self.assertEqual(rc, 0)

        self.assertFalse(work.exists())
        moved = src / "bundle"
        self.assertTrue(moved.is_dir())

        self.assertFalse((src / "orig1.txt").exists())
        self.assertFalse((src / "orig2.txt").exists())
        self.assertTrue((src / "unrelated.txt").is_file())

        f1 = moved / "renamed1.txt"
        f2 = moved / "renamed2.txt"
        self.assertTrue(f1.is_file() and not f1.is_symlink())
        self.assertTrue(f2.is_file() and not f2.is_symlink())
        self.assertEqual(f1.read_text(), "hello 1")
        self.assertEqual(f2.read_text(), "hello 2")
        self.assertEqual((moved / "extra.txt").read_text(), "regular file")

    def test_skip_directory_without_symlinks(self) -> None:
        work = self.root / "plain"
        work.mkdir()
        (work / "file.txt").write_text("data")

        rc = back2src.main(["-v", str(work)])
        self.assertEqual(rc, 0)
        self.assertTrue(work.is_dir())
        self.assertEqual((work / "file.txt").read_text(), "data")

    def test_skip_multiple_source_directories(self) -> None:
        src1 = self.root / "src1"
        src2 = self.root / "src2"
        src1.mkdir()
        src2.mkdir()
        (src1 / "a.txt").write_text("a")
        (src2 / "b.txt").write_text("b")

        work = self.root / "mixed"
        work.mkdir()
        (work / "link_a").symlink_to(src1 / "a.txt")
        (work / "link_b").symlink_to(src2 / "b.txt")

        rc = back2src.main(["-v", str(work)])
        self.assertEqual(rc, 0)
        self.assertTrue(work.is_dir())
        self.assertTrue((work / "link_a").is_symlink())
        self.assertTrue((work / "link_b").is_symlink())
        self.assertTrue((src1 / "a.txt").is_file())
        self.assertTrue((src2 / "b.txt").is_file())

    def test_dry_run_makes_no_changes(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("orig")

        work = self.root / "target"
        work.mkdir()
        (work / "alias.txt").symlink_to(src / "orig.txt")

        rc = back2src.main(["--dry-run", str(work)])
        self.assertEqual(rc, 0)
        self.assertTrue(work.is_dir())
        self.assertTrue((work / "alias.txt").is_symlink())
        self.assertTrue((src / "orig.txt").is_file())
        self.assertFalse((src / "target").exists())

    def test_already_inside_source_directory(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("content")

        sub = src / "sub"
        sub.mkdir()
        (sub / "nice.txt").symlink_to(src / "orig.txt")

        rc = back2src.main([str(sub)])
        self.assertEqual(rc, 0)
        self.assertTrue(sub.is_dir())
        self.assertFalse((src / "orig.txt").exists())
        self.assertTrue((sub / "nice.txt").is_file() and not (sub / "nice.txt").is_symlink())
        self.assertEqual((sub / "nice.txt").read_text(), "content")

    def test_broken_symlink_error_and_ignore_broken(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "good.txt").write_text("ok")

        work = self.root / "with_broken"
        work.mkdir()
        (work / "good_link").symlink_to(src / "good.txt")
        (work / "dead_link").symlink_to(src / "missing.txt")

        rc = back2src.main([str(work)])
        self.assertEqual(rc, 1)
        self.assertTrue(work.is_dir())
        self.assertTrue((src / "good.txt").is_file())

        rc = back2src.main(["--ignore-broken", str(work)])
        self.assertEqual(rc, 0)
        moved = src / "with_broken"
        self.assertTrue(moved.is_dir())
        self.assertEqual((moved / "good_link").read_text(), "ok")
        self.assertTrue((moved / "dead_link").is_symlink())

    def test_duplicate_target_symlinks_require_hardlinks_flag(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("same")

        work = self.root / "dup"
        work.mkdir()
        (work / "a.txt").symlink_to(src / "orig.txt")
        (work / "b.txt").symlink_to(src / "orig.txt")

        # Without --hardlinks: rejected
        rc = back2src.main([str(work)])
        self.assertEqual(rc, 1)
        self.assertTrue(work.is_dir())
        self.assertTrue((src / "orig.txt").is_file())

        # With --hardlinks: moved + hard-linked
        rc = back2src.main(["--hardlinks", str(work)])
        self.assertEqual(rc, 0)
        self.assertFalse(work.exists())
        self.assertFalse((src / "orig.txt").exists())

        a = src / "dup" / "a.txt"
        b = src / "dup" / "b.txt"
        self.assertTrue(a.is_file() and not a.is_symlink())
        self.assertTrue(b.is_file() and not b.is_symlink())
        self.assertEqual(a.read_text(), "same")
        self.assertEqual(b.read_text(), "same")
        self.assertEqual(a.stat().st_ino, b.stat().st_ino)
        self.assertEqual(a.stat().st_nlink, 2)

    def test_duplicate_target_symlinks_rejected_without_hardlink_support(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("same")

        work = self.root / "dup"
        work.mkdir()
        (work / "a.txt").symlink_to(src / "orig.txt")
        (work / "b.txt").symlink_to(src / "orig.txt")

        orig_fn = back2src.supports_hardlinks
        back2src.supports_hardlinks = lambda _d, _f: False
        try:
            rc = back2src.main(["--hardlinks", str(work)])
        finally:
            back2src.supports_hardlinks = orig_fn

        self.assertEqual(rc, 1)
        self.assertTrue(work.is_dir())
        self.assertTrue((src / "orig.txt").is_file())

    def test_rooted_preserves_subpath_and_prunes_empty_parents(self) -> None:
        dl = self.root / "data" / "downloads"
        tv = self.root / "data" / "tv"
        dl.mkdir(parents=True)
        tv.mkdir(parents=True)
        (dl / "raw_m.mkv").write_text("movie")
        (dl / "raw_m.srt").write_text("subs")
        (tv / "ep01.mkv").write_text("episode1")

        work = self.root / "work"
        (work / "movie-a" / "subs").mkdir(parents=True)
        (work / "movie-a" / "Movie A.mkv").symlink_to(dl / "raw_m.mkv")
        (work / "movie-a" / "subs" / "Movie A.srt").symlink_to(dl / "raw_m.srt")
        (work / "series" / "s01").mkdir(parents=True)
        (work / "series" / "s01" / "E01.mkv").symlink_to(tv / "ep01.mkv")

        rc = back2src.main(["--rooted", "-r", str(work)])
        self.assertEqual(rc, 0)

        # work/movie-a -> data/downloads/work/movie-a (preserving subtree)
        self.assertEqual((dl / "work" / "movie-a" / "Movie A.mkv").read_text(), "movie")
        self.assertEqual((dl / "work" / "movie-a" / "subs" / "Movie A.srt").read_text(), "subs")
        # work/series/s01 -> data/tv/work/series/s01 (or work/series -> data/tv/work/series)
        self.assertEqual((tv / "work" / "series" / "s01" / "E01.mkv").read_text(), "episode1")

        # Empty parents pruned
        self.assertFalse(work.exists())

    def test_parse_size(self) -> None:
        self.assertEqual(back2src.parse_size("0"), 0)
        self.assertEqual(back2src.parse_size("512"), 512)
        self.assertEqual(back2src.parse_size("1K"), 1024)
        self.assertEqual(back2src.parse_size("2M"), 2 * 1024 ** 2)
        self.assertEqual(back2src.parse_size("1G"), 1024 ** 3)
        self.assertEqual(back2src.parse_size("1.5K"), 1536)

    def test_pin_size_skips_dir_with_large_regular_file(self) -> None:
        src = self.root / "src"
        src.mkdir()
        # Source file is large (2048 bytes) — symlinks to large files should NOT pin the dir
        (src / "big_src.bin").write_bytes(b"x" * 2048)

        work = self.root / "bundle"
        work.mkdir()
        (work / "link.bin").symlink_to(src / "big_src.bin")
        # Regular file in work dir is 1024 bytes
        (work / "local.bin").write_bytes(b"y" * 1024)

        # With -s 1K: local.bin (1024 >= 1024) pins and skips the directory
        rc = back2src.main(["-s", "1K", str(work)])
        self.assertEqual(rc, 0)
        self.assertTrue(work.is_dir())
        self.assertTrue((src / "big_src.bin").is_file())

        # With -s 0 (disabled): directory is processed even though local.bin is 1024 bytes
        rc = back2src.main(["-s", "0", str(work)])
        self.assertEqual(rc, 0)
        self.assertFalse(work.exists())
        self.assertTrue((src / "bundle" / "link.bin").is_file())
        self.assertTrue((src / "bundle" / "local.bin").is_file())

    def test_pin_size_applies_to_recursively_scanned_dirs_not_blocking_root(self) -> None:
        dl = self.root / "data" / "downloads"
        dl.mkdir(parents=True)
        (dl / "raw_a.mkv").write_bytes(b"a" * 2048)
        (dl / "raw_b.srt").write_text("subtitles")

        # Case 1: pinned file inside sibling subdir (both point to same src dir)
        work = self.root / "work"
        (work / "movie-a").mkdir(parents=True)
        (work / "movie-a" / "Movie A.mkv").symlink_to(dl / "raw_a.mkv")
        (work / "movie-b").mkdir(parents=True)
        (work / "movie-b" / "Movie B.mkv").write_bytes(b"z" * 1024)  # >= 1K -> pinned!
        (work / "movie-b" / "Movie B.srt").symlink_to(dl / "raw_b.srt")
        # Also a large file directly in dir-argument work
        (work / "root_big.iso").write_bytes(b"r" * 1024)

        rc = back2src.main(["--rooted", "-r", "-s", "1K", str(work)])
        self.assertEqual(rc, 0)

        # movie-a was NOT pinned -> moved into dl/work/movie-a
        self.assertFalse((work / "movie-a").exists())
        self.assertEqual((dl / "work" / "movie-a" / "Movie A.mkv").read_bytes(), b"a" * 2048)

        # movie-b IS pinned -> stayed untouched
        self.assertTrue((work / "movie-b" / "Movie B.mkv").is_file())
        self.assertTrue((work / "movie-b" / "Movie B.srt").is_symlink())
        self.assertTrue((dl / "raw_b.srt").is_file())
        # root_big.iso stayed in work
        self.assertTrue((work / "root_big.iso").is_file())

    def test_recursive_non_rooted_descends_past_pinned_parent(self) -> None:
        dl = self.root / "data" / "downloads"
        dl.mkdir(parents=True)
        (dl / "raw_a.mkv").write_text("movie-a")
        (dl / "raw_sub.mkv").write_text("nested-movie")

        work = self.root / "work"
        (work / "movie-a").mkdir(parents=True)
        (work / "movie-a" / "A.mkv").symlink_to(dl / "raw_a.mkv")
        # Pinned directory containing an unpinned child directory
        (work / "pinned" / "child").mkdir(parents=True)
        (work / "pinned" / "huge.bin").write_bytes(b"p" * 1024)
        (work / "pinned" / "child" / "C.mkv").symlink_to(dl / "raw_sub.mkv")

        rc = back2src.main(["-r", "-s", "1K", str(work)])
        self.assertEqual(rc, 0)

        # Non-rooted: moved flat into dl/<name>
        self.assertEqual((dl / "movie-a" / "A.mkv").read_text(), "movie-a")
        self.assertEqual((dl / "child" / "C.mkv").read_text(), "nested-movie")
        # Pinned dir remains with its huge file
        self.assertTrue((work / "pinned" / "huge.bin").is_file())
        self.assertFalse((work / "pinned" / "child").exists())

    def test_destination_collision_rejected(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("x")
        (src / "bundle").mkdir()

        work = self.root / "work" / "bundle"
        work.mkdir(parents=True)
        (work / "alias.txt").symlink_to(src / "orig.txt")

        rc = back2src.main([str(work)])
        self.assertEqual(rc, 1)
        self.assertTrue(work.is_dir())
        self.assertTrue((src / "orig.txt").is_file())

    def test_recursive_option(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "orig.txt").write_text("nested")

        work = self.root / "rec_dir"
        (work / "nested").mkdir(parents=True)
        (work / "nested" / "alias.txt").symlink_to(src / "orig.txt")

        rc = back2src.main([str(work)])
        self.assertEqual(rc, 0)
        self.assertTrue(work.is_dir())

        rc = back2src.main(["-r", str(work)])
        self.assertEqual(rc, 0)
        moved = src / "rec_dir"
        self.assertTrue(moved.is_dir())
        f = moved / "nested" / "alias.txt"
        self.assertTrue(f.is_file() and not f.is_symlink())
        self.assertEqual(f.read_text(), "nested")

    def test_batch_multiple_dirs(self) -> None:
        src = self.root / "src"
        src.mkdir()
        (src / "f1").write_text("1")
        (src / "f2").write_text("2")

        d1 = self.root / "d1"
        d2 = self.root / "d2"
        d3 = self.root / "d3"
        d1.mkdir()
        d2.mkdir()
        d3.mkdir()
        (d1 / "a").symlink_to(src / "f1")
        (d3 / "b").symlink_to(src / "f2")

        rc = back2src.main([str(d1), str(d2), str(d3)])
        self.assertEqual(rc, 0)
        self.assertFalse(d1.exists())
        self.assertTrue(d2.exists())
        self.assertFalse(d3.exists())
        self.assertEqual((src / "d1" / "a").read_text(), "1")
        self.assertEqual((src / "d3" / "b").read_text(), "2")

    def test_symlink_to_directory_target(self) -> None:
        src = self.root / "src"
        orig_sub = src / "orig_folder"
        orig_sub.mkdir(parents=True)
        (orig_sub / "inside.txt").write_text("inside")

        work = self.root / "pack"
        work.mkdir()
        (work / "renamed_folder").symlink_to(orig_sub)

        rc = back2src.main([str(work)])
        self.assertEqual(rc, 0)
        moved_sub = src / "pack" / "renamed_folder"
        self.assertTrue(moved_sub.is_dir() and not moved_sub.is_symlink())
        self.assertEqual((moved_sub / "inside.txt").read_text(), "inside")
        self.assertFalse(orig_sub.exists())


if __name__ == "__main__":
    unittest.main()
