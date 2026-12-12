import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from disk_audit import scan
from duplicates import inspect_files
from report import compare, previous, summarize


class ReportTests(unittest.TestCase):
    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_inventory_and_projection_are_separate(self) -> None:
        (self.root / "opaque").write_bytes(b"x" * 8000)
        with patch("disk_audit.private_reader", return_value=lambda *_: 4096):
            raw = scan(self.root)
        raw["volume"] = {"capacity": 10_000, "volumeUsed": 6000}
        raw["freeAfter"] = 3000
        result = summarize(raw)
        self.assertEqual(result["projectedFree"], 3000)
        self.assertEqual(result["selectedFree"], 3000)
        self.assertEqual(result["unattributed"], 1904)
        self.assertEqual(result["outsideVolume"], 1000)
        self.assertEqual(result["eligibleCount"], 0)
        self.assertNotIn("opaque", json.dumps(result))
        raw["groups"] = {}
        with self.assertRaises(ValueError):
            summarize(raw)

    def test_file_age_or_path_is_not_approval(self) -> None:
        (self.root / "ignored").write_bytes(b"x")
        (self.root / ".ssh").mkdir()
        for label, expected in (("backups", "protect"), ("ai-history", "protect"),
                                ("ci", "review"), ("unknown", "hold")):
            with patch("disk_audit.category", return_value=label), patch(
                    "disk_audit.private_reader", return_value=lambda *_: 4096):
                result = json.loads(json.dumps(summarize(scan(self.root))))
            self.assertTrue(result["partial"])
            self.assertEqual(result["groups"][0]["decision"], expected)
            self.assertEqual(result["eligibleCount"], 0)

    def test_same_scope_delta_and_coverage(self) -> None:
        first = summarize(scan(self.root))
        (self.root / ".env").touch()
        second = summarize(scan(self.root))
        first.update(endUTC="2026-01-01T00:00:00+00:00", free=5000)
        second.update(endUTC="2026-01-01T00:00:10+00:00", free=4900)
        delta = compare(second, first)
        self.assertEqual(delta["freeChange"], -100)
        self.assertEqual(delta["elapsedSeconds"], 10)
        self.assertTrue(delta["coverageChanged"])
        self.assertTrue(delta["partial"])
        for key, value in (("schema", 3), ("rules", 2), ("scope", "elsewhere"),
                           ("private", 5), ("endUTC", second["endUTC"])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(second, {**first, key: value})

    def test_comparison_rejects_symlink_and_oversize(self) -> None:
        path = self.root / "before.json"
        path.write_text(json.dumps(summarize(scan(self.root))))
        self.assertEqual(previous(path)["schema"], 1)
        alias = self.root / "alias"
        alias.symlink_to(path)
        with self.assertRaises(OSError):
            previous(alias)
        path.write_bytes(b" " * 2_000_001)
        with self.assertRaises(ValueError):
            previous(path)

    def test_duplicates_private_and_protected(self) -> None:
        for name in ("one", "two", "three", "four", ".secret", "piece.part", "old.dmg"):
            (self.root / name).write_bytes(b"same")
        os.link(self.root / "four", self.root / "link")
        (self.root / "redirect").symlink_to(self.root / "one")
        (self.root / "diff").write_bytes(b"else")
        report = inspect_files(self.root)
        self.assertEqual(report["extraCopies"], 2)
        self.assertEqual(report["extraLogical"], 8)
        self.assertEqual(report["hashed"], 4)
        self.assertEqual(report["reclaimable"], 0)
        self.assertNotIn("three", json.dumps(report))
        self.assertEqual((self.root / "two").read_bytes(), b"same")

    def test_protected_content_is_never_opened(self) -> None:
        from archive_review import review
        for folder in ("CloudStorage", ".test-backups", "OneDrive - Work", "recovery", ".codex"):
            path = self.root / folder
            path.mkdir()
            for reader in (review, inspect_files):
                with self.subTest(folder=folder), self.assertRaises(ValueError):
                    reader(path)

    def test_private_folders_are_excluded_only_in_restricted_scan(self) -> None:
        for folder in ("Music", "Pictures", "Desktop", "Downloads", "Library/Containers",
                       "Library/Photos", "Library/MediaAnalysis", "Projects", "Projects/Test.photoslibrary"):
            directory = self.root / folder
            directory.mkdir(parents=True)
            (directory / "test").write_bytes(b"a")
        with patch("disk_audit.Path.home", return_value=self.root):
            all_files = summarize(scan(self.root))
            safe = summarize(scan(self.root, skip_private=True))
        self.assertEqual(all_files["files"], 9)
        self.assertEqual(safe["files"], 1)
        self.assertEqual(safe["exclusions"], {"privateFolder": 8})
        self.assertTrue(safe["partial"])
        self.assertNotEqual(safe["scope"], all_files["scope"])

    def test_digest_is_not_proof_of_equality(self) -> None:
        (self.root / "a").write_bytes(b"a")
        (self.root / "b").write_bytes(b"b")
        with patch("duplicates.digest", return_value=b"collision"), self.assertRaises(ValueError):
            inspect_files(self.root)

    def test_content_changes_abort(self) -> None:
        for name in ("a", "b"):
            (self.root / name).write_bytes(b"same")

        def changed(parent: int, item: tuple[str, os.stat_result]) -> bytes:
            (self.root / item[0]).write_bytes(b"longer")
            return b"same"

        with patch("duplicates.digest", side_effect=changed), self.assertRaises(ValueError):
            inspect_files(self.root)
