import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from preview import Candidate, fingerprint, rehearse
from test_preview import candidates


class FixtureRehearsal(unittest.TestCase):
    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.source = self.base / "generated"
        self.source.write_bytes(b"synthetic build log" * 1024)
        self.keeper = self.base / "untouched"
        self.keeper.write_bytes(b"restore point")
        self.saved = self.base / "quarantine"
        self.journal = self.base / "journal"
        self.original = self.source.read_bytes()
        self.scope, candidate = self.observe()
        self.selected = (candidate.identity,)
        self.proof = fingerprint(self.scope, 50_000, [candidate], self.selected, 100)

    def observe(self) -> tuple[str, Candidate]:
        info = self.source.lstat()
        if self.source.is_symlink() or not self.source.is_file() or info.st_nlink != 1:
            raise ValueError("Test source changed")
        payload = (sorted(p.name for p in self.base.iterdir()),
                   self.keeper.stat().st_ino, self.keeper.read_bytes().hex(),
                   self.source.read_bytes().hex())
        scope = hashlib.sha256(json.dumps(payload).encode()).hexdigest()
        return scope, Candidate(info.st_dev, info.st_ino, info.st_mtime_ns,
                                info.st_size, "cache", candidates()[0].facts)

    def stage(self, *, stop: bool = False, active: bool = False) -> None:
        scope, candidate = self.observe()
        if active:
            candidate.facts["activeRunner"] = True
        rehearse(self.proof, scope, 50_000, [candidate], self.selected, 100, 95, set())
        with self.journal.open("x") as journal:
            journal.write(self.proof)
            journal.flush()
            os.fsync(journal.fileno())
        if stop:
            return
        os.link(self.source, self.saved, follow_symlinks=False)
        self.source.unlink()

    def test_interrupted_stage_and_manual_restore(self) -> None:
        self.stage()
        self.assertFalse(self.source.exists())
        self.assertEqual(self.journal.read_text(), self.proof)
        self.assertEqual(self.saved.read_bytes(), self.original)
        with self.assertRaises(OSError):
            self.stage()
        os.link(self.saved, self.source, follow_symlinks=False)
        self.saved.unlink()
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(self.keeper.read_bytes(), b"restore point")
        with self.assertRaises(ValueError):
            self.stage()

    def test_cancel_after_record_without_replay(self) -> None:
        self.stage(stop=True)
        with self.assertRaises(ValueError):
            self.stage()
        self.assertFalse(self.saved.exists())
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_new_child_or_active_worker(self) -> None:
        with self.assertRaises(ValueError):
            self.stage(active=True)
        (self.base / "new").touch()
        with self.assertRaises(ValueError):
            self.stage()
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertFalse(self.journal.exists())

    def test_symlink_substitution(self) -> None:
        self.source.rename(self.base / "kept")
        self.source.symlink_to(self.keeper)
        with self.assertRaises(ValueError):
            self.stage()
        self.assertEqual(self.keeper.read_bytes(), b"restore point")
        self.assertEqual((self.base / "kept").read_bytes(), self.original)

    def test_receipt_failure_stops_before_move(self) -> None:
        with patch("os.fsync", side_effect=OSError("fixture failure")), self.assertRaises(OSError):
            self.stage()
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertFalse(self.saved.exists())
