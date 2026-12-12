import ctypes
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

import bundle


class BundleTests(unittest.TestCase):
    temp: tempfile.TemporaryDirectory[str] | None = None
    base = Path()
    root = Path()
    data = b''
    archive = Path()

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / 'source'
        self.root.mkdir(mode=0o700)
        (self.root / 'nested').mkdir()
        self.data = b'synthetic fixture\n' * 10000
        for name in ('a', 'nested/b'):
            p = self.root / name
            p.write_bytes(self.data)
            p.chmod(0o640)
            os.utime(p, ns=(1_700_000_000_123456789, 1_700_000_000_123456789))
        self.archive = self.base / 'fixture.zip'

    def create(self) -> dict[str, Any]:
        return bundle.create(self.root, ['a', 'nested/b'], self.archive, fixture=True)

    def intact(self) -> None:
        for name in ('a', 'nested/b'):
            p = self.root / name
            self.assertEqual(p.read_bytes(), self.data)
            self.assertEqual(p.stat().st_mode & 0o777, 0o640)
            self.assertEqual(p.stat().st_mtime_ns, 1_700_000_000_123456789)

    def rewrite(self, mutate: object) -> None:
        with zipfile.ZipFile(self.archive) as z:
            entries = {i.filename: z.read(i) for i in z.infolist()}
        if callable(mutate):
            mutate(entries)
        self.archive.unlink()
        with zipfile.ZipFile(self.archive, 'w') as z:
            for name, data in entries.items():
                z.writestr(name, data)

    def test_fresh_process_roundtrip_and_allocation(self) -> None:
        report = self.create()
        self.assertEqual(report['unique_blobs'], 1)
        self.assertGreater(report['archive_allocated_bytes'], 0)
        destination = self.base / 'restored'
        command = [sys.executable, '-B', str(Path(bundle.__file__).absolute())]
        subprocess.run(command + ['verify', str(self.archive)], check=True, capture_output=True)
        subprocess.run(command + ['restore', str(self.archive), str(destination)], check=True, capture_output=True)
        for name in ('a', 'nested/b'):
            p = destination / name
            self.assertEqual(p.read_bytes(), self.data)
            self.assertEqual(p.stat().st_mode & 0o777, 0o640)
            self.assertEqual(p.stat().st_mtime_ns, 1_700_000_000_123456789)
            fd = os.open(p, os.O_RDONLY)
            try:
                original = os.open(self.root / name, os.O_RDONLY)
                try:
                    self.assertEqual(bundle._xattrs(fd), bundle._xattrs(original))
                finally:
                    os.close(original)
            finally:
                os.close(fd)
        print('Synthetic measurements', json.dumps(report, sort_keys=True))
        self.intact()

    def test_collision_does_not_overwrite(self) -> None:
        self.archive.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            self.create()
        self.assertEqual(self.archive.read_bytes(), b'keep')
        self.archive.unlink()
        self.create()
        destination = self.base / 'restored'
        destination.mkdir()
        with self.assertRaises(FileExistsError):
            bundle.restore(self.archive, destination)
        self.intact()

    def test_links_paths_and_hardlinks_rejected(self) -> None:
        (self.root / 'link').symlink_to(self.root / 'a')
        os.link(self.root / 'a', self.root / 'hard')
        for names in (['../escape'], ['/absolute'], ['nested/../a'], ['link'], ['hard']):
            with self.assertRaises((bundle.BundleError, OSError)):
                bundle.create(self.root, names, self.archive, fixture=True)
        self.assertFalse(self.archive.exists())
        self.intact()

    def test_limits_space_and_interruption_preserve_source(self) -> None:
        with patch.object(bundle, 'LIMIT', 10), self.assertRaises(bundle.BundleError):
            self.create()
        with patch.object(bundle, '_space', side_effect=bundle.BundleError('no space')), self.assertRaises(bundle.BundleError):
            self.create()
        with patch.object(bundle.subprocess, 'run', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.create()
        self.assertFalse(self.archive.exists())
        self.assertEqual(list(self.base.glob('.bundle-*')), [])
        self.intact()

    def test_content_corruption(self) -> None:
        self.create()
        def change(entries: dict[str, bytes]) -> None:
            key = next(k for k in entries if k.startswith('blobs/'))
            entries[key] = b'x' * len(entries[key])
        self.rewrite(change)
        with self.assertRaises(bundle.BundleError):
            bundle.verify(self.archive)
        with self.assertRaises(bundle.BundleError):
            bundle.restore(self.archive, self.base / 'bad-restore')
        self.intact()

    def test_manifest_hash_and_malicious_paths(self) -> None:
        self.create()
        def change(entries: dict[str, bytes]) -> None:
            envelope = json.loads(entries['manifest.json'])
            envelope['manifest']['files'][0]['path'] = '../escape'
            entries['manifest.json'] = bundle._json(envelope)
        self.rewrite(change)
        with self.assertRaises(bundle.BundleError):
            bundle.verify(self.archive)
        def rehash(entries: dict[str, bytes]) -> None:
            envelope = json.loads(entries['manifest.json'])
            envelope['sha256'] = hashlib.sha256(bundle._json(envelope['manifest'])).hexdigest()
            entries['manifest.json'] = bundle._json(envelope)
        self.rewrite(rehash)
        with self.assertRaises(bundle.BundleError):
            bundle.restore(self.archive, self.base / 'bad')
        self.assertFalse((self.base / 'escape').exists())
        self.intact()

    def test_xattrs_preserved(self) -> None:
        key = 'com.example.fixture' if sys.platform == 'darwin' else 'user.fixture'
        if sys.platform == 'darwin':
            libc = ctypes.CDLL(None, use_errno=True)
            self.assertEqual(libc.setxattr(os.fsencode(self.root / 'a'), key.encode(), b'preserve', 8, 0, 0), 0)
        else:
            attribute = 'setxattr'
            getattr(os, attribute)(self.root / 'a', key, b'preserve')
        self.create()
        bundle.restore(self.archive, self.base / 'attrs')
        fd = os.open(self.root / 'a', os.O_RDONLY)
        try:
            self.assertTrue(bundle._has_xattrs(fd))
        finally:
            os.close(fd)
        self.intact()

    def test_acl_rejected(self) -> None:
        if sys.platform == 'darwin':
            subprocess.run(['/bin/chmod', '+a', 'everyone deny delete', str(self.root / 'a')], check=True)
            try:
                with self.assertRaises(bundle.BundleError):
                    self.create()
                self.intact()
            finally:
                subprocess.run(['/bin/chmod', '-N', str(self.root / 'a')], check=True)

    def test_archive_link_and_truncation(self) -> None:
        self.create()
        link = self.base / 'link.zip'
        link.symlink_to(self.archive)
        with self.assertRaises(OSError):
            bundle.verify(link)
        with self.archive.open('r+b') as stream:
            stream.truncate(10)
        with self.assertRaises(zipfile.BadZipFile):
            bundle.verify(self.archive)
        self.intact()


if __name__ == '__main__':
    unittest.main()
