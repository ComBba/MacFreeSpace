import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from archive_review import MAX_BYTES, review
from disk_audit import MASK, category, decode, scan


class AuditTests(unittest.TestCase):
    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        self.tree = tempfile.TemporaryDirectory()
        self.addCleanup(self.tree.cleanup)
        self.root = Path(self.tree.name).resolve()

    def make(self, name: str, payload: bytes = b"hello") -> Path:
        p = self.root / name
        p.write_bytes(payload)
        os.utime(p, (1_600_000_000, 1_600_000_000))
        return p

    def test_darwin_attribute_contract(self) -> None:
        raw = struct.pack("=6IQQ", 40, MASK, 0, 0, 0, 8, 900, 2**34)
        self.assertEqual(decode(raw, 900), 2**34)
        self.assertIsNone(decode(raw, 901))
        for i in (0, 7, 20):
            corrupted = bytearray(raw)
            corrupted[i] = 0
            self.assertIsNone(decode(bytes(corrupted), 900))
        self.assertIsNone(decode(raw[:-1], 900))

    def test_category_boundaries(self) -> None:
        self.assertEqual(category("/Users/test/.cache/huggingface/model", "/Users/test"), "models")
        self.assertEqual(category("/Users/test2/.cache/huggingface/model", "/Users/test"), "other-users")
        self.assertEqual(category("/Users/test/.cache/huggingface2/model", "/Users/test"), "other-cache")

    def test_inventory_does_not_consume_content(self) -> None:
        p = self.make("confidential-filename.py", b"not-for-report")
        os.link(p, self.root / "hardlink")
        (self.root / "loop").symlink_to(self.root, target_is_directory=True)
        self.make(".env.local")
        (self.root / ".ssh").mkdir()
        self.make(".ssh/not-for-report")
        with patch("builtins.open", side_effect=AssertionError("content opened")):
            report = scan(self.root)
        result = json.loads(json.dumps(report))
        self.assertEqual(result["totals"]["files"], 1)
        self.assertEqual(result["totals"]["logical"], p.stat().st_size)
        self.assertEqual(result["skipped"], {"excluded": 2, "duplicateLink": 1, "linkOrSpecial": 1})
        self.assertNotIn("confidential-filename", json.dumps(report))

    def test_unknown_is_not_zero(self) -> None:
        self.make("file", b"A" * 8192)
        with patch("disk_audit.private_reader", return_value=lambda *_: None):
            totals = json.loads(json.dumps(scan(self.root)))["totals"]
        self.assertEqual(totals["unknownFiles"], 1)
        self.assertGreater(totals["unknownAllocated"], 0)
        self.assertNotIn("private", totals)

    def test_no_symlink_or_protected_root(self) -> None:
        link = self.root / "redirect"
        link.symlink_to(self.root, target_is_directory=True)
        for p in (link, self.root / ".ssh", self.root / ".env"):
            for fn in (review, scan):
                with self.subTest(path=p), self.assertRaises(ValueError):
                    fn(p)

    @unittest.skipUnless(sys.platform == "darwin", "APFS")
    def test_live_private_size(self) -> None:
        p = self.make("bytes", os.urandom(131072))
        size = json.loads(json.dumps(scan(self.root)))["totals"]["private"]
        self.assertGreater(size, 0)
        self.assertLessEqual(size, p.stat().st_blocks * 512)

    def test_older_documents_aggregate_unique_payloads(self) -> None:
        content = b"archive fixture\n" * 8192
        for name in ("first.py", "second.md", "other.ts"):
            self.make(name, content if name != "other.ts" else content + b"!")
        self.make(".env.py")
        self.make("credentials.ts")
        self.make("log.log")
        self.make("recent.md").touch()
        p = self.make("sparse.py")
        with p.open("ab") as f:
            f.truncate(MAX_BYTES + 1)
        os.utime(p, (1_600_000_000, 1_600_000_000))
        (self.root / "alias.py").symlink_to(p)
        before = sorted(self.root.iterdir())
        with patch("archive_review.private_reader", return_value=lambda *_: 1024**2):
            report = json.loads(json.dumps(review(self.root)))
            repeated = review(self.root)
        self.assertEqual(report["measurements"]["files"], 3)
        self.assertEqual(report["measurements"]["uniqueFrames"], 2)
        self.assertEqual(report["measurements"]["repeatedContent"], 1)
        self.assertEqual(report["review"]["decision"], "inspect")
        self.assertFalse(report["eligibleToReplace"])
        self.assertEqual(report["review"]["archiveNet"],
                         3 * 1024**2 - report["estimatedAllocation"] - report["reserve"])
        self.assertEqual(report["manifestSHA256"], repeated["manifestSHA256"])
        self.assertEqual(before, sorted(self.root.iterdir()))
        self.assertNotIn("first.py", json.dumps(report))

    def test_unverified_size_and_damaged_frame(self) -> None:
        p = self.make("fixture.py")
        with patch("archive_review.private_reader", return_value=lambda *_: None):
            report = json.loads(json.dumps(review(self.root)))
            self.assertEqual(report["excluded"]["unknownPrivate"], 1)
            self.assertEqual(report["estimatedAllocation"], 0)
        with patch("archive_review.private_reader", return_value=lambda *_: 4096), \
                patch("archive_review.zstd.decompress", return_value=b"damaged"), \
                self.assertRaises(ValueError):
            review(self.root)
        self.assertEqual(p.read_bytes(), b"hello")

    def test_logs_do_not_include_subfolders(self) -> None:
        p = self.make("one.log")
        (self.root / "sub").mkdir()
        self.make("sub/two.log")
        self.make("three.md")
        with patch("archive_review.private_reader", return_value=lambda *_: 4096):
            first = json.loads(json.dumps(review(self.root, logs=True)))
            self.assertEqual(first["measurements"]["files"], 1)
            self.make(p.name, b"HELLO")
            self.assertNotEqual(first["manifestSHA256"], review(self.root, logs=True)["manifestSHA256"])

    def test_verify_every_duplicate_and_skip_git(self) -> None:
        for name in ("a.md", "b.ts", "c.py"):
            self.make(name, b"common" * 2000)
        for name in ("worktree", "repo"):
            (self.root / name).mkdir()
            self.make(name + "/ignored.py")
        self.make("worktree/.git")
        (self.root / "repo" / ".git").mkdir()
        with patch("archive_review.private_reader", return_value=lambda *_: 8192):
            result = json.loads(json.dumps(review(self.root, verify_paths=True)))
        self.assertEqual(result["measurements"]["verifiedPaths"], 3)
        self.assertEqual(result["measurements"]["uniqueFrames"], 1)
        self.assertEqual(result["excluded"]["gitTree"], 2)

    def test_reject_corrupt_reused_frame(self) -> None:
        self.make("one.md")
        self.make("two.md")
        with patch("archive_review.private_reader", return_value=lambda *_: 4096), \
                patch("archive_review.zstd.decompress", side_effect=[b"hello", b"hello", b"err"]), \
                self.assertRaisesRegex(ValueError, "individual path"):
            review(self.root, verify_paths=True)
