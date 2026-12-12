import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import BinaryIO
from unittest.mock import patch

from compression import zstd

import archive_probe


class ArchiveProbeTests(unittest.TestCase):
    def test_full_roundtrip_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "generated"
            payload = b"generated sample\n" * 200_000
            path.write_bytes(payload)
            original = path.stat()
            result = archive_probe.probe([path])
            self.assertEqual(result["logical"], len(payload))
            self.assertEqual(result["files"], 1)
            self.assertEqual(result["verified"], 1)
            self.assertGreater(result["compressed"], len(zstd.compress(payload)))
            self.assertEqual(path.read_bytes(), payload)
            self.assertEqual(path.stat().st_mtime_ns, original.st_mtime_ns)

    def test_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "empty"
            path.touch()
            self.assertEqual(archive_probe.probe([path])["verified"], 1)
        self.assertEqual(archive_probe.probe([])["compressed"], 0)

    def test_reject_links_duplicates_and_nonregular(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = root / "generated"
            path.write_bytes(b"sample")
            link = root / "link"
            link.symlink_to(path)
            parent_link = root / "parent-link"
            parent_link.symlink_to(root, target_is_directory=True)
            for paths in ([link], [root], [path, path], [parent_link / path.name]):
                with self.subTest(paths=paths), self.assertRaises(archive_probe.ProbeError):
                    archive_probe.probe(paths)
            os.link(path, root / "hardlink")
            with self.assertRaises(archive_probe.ProbeError):
                archive_probe.probe([path])

    def test_corruption_truncation_trailing_and_wrong_hash(self) -> None:
        payload = b"generated corruption sample" * 100_000
        frame = zstd.compress(payload)
        digest = hashlib.sha256(payload).hexdigest()
        for candidate in (frame[:-1], frame + b"extra", frame[:8] + b"broken" + frame[14:]):
            with self.subTest(length=len(candidate)), self.assertRaises(
                    (archive_probe.ProbeError, zstd.ZstdError)):
                archive_probe._verify(io.BytesIO(candidate), digest, len(payload))
        with self.assertRaises(archive_probe.ProbeError):
            archive_probe._verify(io.BytesIO(frame), "wrong", len(payload))

    def test_detect_replacement_during_compression(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "generated"
            path.write_bytes(b"sample")
            original = archive_probe._verify

            def replace(stream: BinaryIO, digest: str, size: int) -> None:
                original(stream, digest, size)
                path.unlink()
                path.symlink_to("missing")

            with patch.object(archive_probe, "_verify", side_effect=replace), \
                    self.assertRaises(archive_probe.ProbeError):
                archive_probe.probe([path])

    def test_synthetic_real_restore_and_allocation(self) -> None:
        result = archive_probe.synthetic_check()
        self.assertEqual(result["verified"], 1)
        self.assertGreater(result["source_allocated"], 0)
        self.assertGreater(result["restored_allocated"], 0)
        self.assertGreater(result["compressed_allocated"], 0)
        self.assertLess(result["compressed"], result["logical"])
        for key in ("free_before", "free_during", "free_after"):
            self.assertGreater(result[key], 0)

    def test_reject_dataless_before_file_open(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "generated"
            path.write_bytes(b"sample")
            info = path.stat()
            dataless = SimpleNamespace(st_mode=info.st_mode, st_nlink=1,
                                       st_flags=0x40000000)
            with patch.object(archive_probe.os, "stat", return_value=dataless), \
                    patch.object(archive_probe.os, "open", wraps=os.open) as opened, \
                    self.assertRaises(archive_probe.ProbeError):
                archive_probe.probe([path])
            self.assertNotIn(path.name, [call.args[0] for call in opened.call_args_list])

    def test_small_probe_never_creates_disk_temporary_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "generated"
            path.write_bytes(b"small synthetic sample")
            with patch.object(tempfile, "TemporaryFile", side_effect=AssertionError):
                self.assertEqual(archive_probe.probe([path])["verified"], 1)


if __name__ == "__main__":
    unittest.main()
