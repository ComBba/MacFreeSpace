"""Read-only zstd estimates. No extraction-to-path API is provided.

Compressed totals include complete frames and a proposed JSON record envelope
(8-byte length, path, size, SHA256, mode, mtime), plus one 8-byte magic header.
This is not a tar/zip estimate; directories, ACLs, xattrs and archive indexes
are not represented. Temporary compressed streams can consume scratch space.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from compression import zstd

CHUNK = 1024 * 1024


class ProbeError(ValueError):
    pass


class _ByteReader(Protocol):
    def read(self, size: int = -1, /) -> bytes: ...


def _signature(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _decoded_chunks(stream: _ByteReader) -> Iterator[bytes]:
    decoder = zstd.ZstdDecompressor()
    while block := stream.read(CHUNK):
        if decoder.eof:
            raise ProbeError("Trailing compressed data")
        output = decoder.decompress(block, max_length=CHUNK)
        if output:
            yield output
        while not decoder.needs_input and not decoder.eof:
            output = decoder.decompress(b"", max_length=CHUNK)
            if output:
                yield output
        if decoder.unused_data:
            raise ProbeError("Trailing compressed data")
    if not decoder.eof:
        raise ProbeError("Truncated compressed frame")


def _verify(stream: _ByteReader, digest: str, size: int) -> None:
    actual = hashlib.sha256()
    total = 0
    for block in _decoded_chunks(stream):
        total += len(block)
        if total > size:
            raise ProbeError("Restored size exceeds source size")
        actual.update(block)
    if total != size or actual.hexdigest() != digest:
        raise ProbeError("Full restored SHA256 or size mismatch")


def _probe_one(path: Path) -> tuple[int, int, tuple[int, int]]:
    if ".." in path.parts:
        raise ProbeError("Parent traversal is not accepted")
    absolute = Path(os.path.abspath(path))
    descriptors: list[int] = []
    links: list[tuple[int, str, int]] = []
    try:
        parent = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        descriptors.append(parent)
        for component in absolute.parts[1:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=parent)
            descriptors.append(child)
            links.append((parent, component, child))
            parent = child
        unopened = os.stat(absolute.name, dir_fd=parent, follow_symlinks=False)
        dataless = getattr(stat, "UF_DATALESS", 0x40000000)
        if getattr(unopened, "st_flags", 0) & dataless:
            raise ProbeError("Dataless files must not be hydrated by probing")
        if not stat.S_ISREG(unopened.st_mode) or unopened.st_nlink != 1:
            raise ProbeError("Only singly-linked regular files are accepted")
        fd = os.open(absolute.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=parent)
        descriptors.append(fd)
        links.append((parent, absolute.name, fd))
        before = os.fstat(fd)
        if _signature(before) != _signature(unopened):
            raise ProbeError("Source changed before opening")
        if getattr(before, "st_flags", 0) & dataless:
            raise ProbeError("Source became dataless while opening")
        digest = hashlib.sha256()
        total = 0
        compressor = zstd.ZstdCompressor()
        with tempfile.SpooledTemporaryFile(max_size=8 * CHUNK) as packed:
            while block := os.read(fd, CHUNK):
                total += len(block)
                if total > before.st_size:
                    raise ProbeError("Source grew during compression")
                digest.update(block)
                packed.write(compressor.compress(block))
            packed.write(compressor.flush())
            frame_bytes = packed.tell()
            packed.seek(0)
            _verify(packed, digest.hexdigest(), total)
        if total != before.st_size or _signature(os.fstat(fd)) != _signature(before):
            raise ProbeError("Source changed while probing")
        for directory, name, opened in links:
            current = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if _signature(current) != _signature(os.fstat(opened)):
                raise ProbeError("Path was replaced while probing")
        metadata = json.dumps({"path": str(absolute), "size": total,
                               "sha256": digest.hexdigest(), "mode": before.st_mode,
                               "mtime_ns": before.st_mtime_ns},
                              ensure_ascii=True, separators=(",", ":")).encode()
        return total, frame_bytes + len(metadata) + 8, (before.st_dev, before.st_ino)
    except (OSError, zstd.ZstdError) as error:
        raise ProbeError(f"Cannot safely probe {path}: {error}") from error
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def probe(paths: list[Path]) -> dict[str, int]:
    """Simulate compression and verify every byte; never modify source files.

    Raises on suspicious files, links, duplicate inodes, or detected mutations.
    Metadata checks detect ordinary races, not hostile same-privilege tampering.
    """
    logical = compressed = 0
    seen: set[tuple[int, int]] = set()
    for path in paths:
        size, stored, identity = _probe_one(path)
        if identity in seen:
            raise ProbeError("Duplicate file identity")
        seen.add(identity)
        logical += size
        compressed += stored
    return {"files": len(seen), "logical": logical,
            "compressed": compressed + (8 if seen else 0), "verified": len(seen)}


def synthetic_check() -> dict[str, int]:
    """Restore only generated data inside a newly isolated temporary directory.

    Free-space deltas are noisy filesystem observations, not attributable savings.
    st_blocks * 512 measures the files' reported allocated bytes separately.
    """
    with tempfile.TemporaryDirectory(prefix="archive-probe-synthetic-") as folder:
        root = Path(folder)
        free_before = os.statvfs(root).f_bavail * os.statvfs(root).f_frsize
        payload = b"synthetic-only-zstd-check\n" * 100_000
        with tempfile.TemporaryFile(dir=root) as source, \
                tempfile.TemporaryFile(dir=root) as packed, \
                tempfile.TemporaryFile(dir=root) as restored:
            source.write(payload)
            source.flush()
            os.fsync(source.fileno())
            packed.write(zstd.compress(payload))
            packed.flush()
            os.fsync(packed.fileno())
            compressed = packed.tell()
            packed.seek(0)
            for block in _decoded_chunks(packed):
                restored.write(block)
            restored.flush()
            os.fsync(restored.fileno())
            restored.seek(0)
            digest = hashlib.sha256()
            total = 0
            while block := restored.read(CHUNK):
                total += len(block)
                digest.update(block)
            if total != len(payload) or digest.digest() != hashlib.sha256(payload).digest():
                raise ProbeError("Synthetic restoration failed")
            free_during = os.statvfs(root).f_bavail * os.statvfs(root).f_frsize
            source_allocated = os.fstat(source.fileno()).st_blocks * 512
            compressed_allocated = os.fstat(packed.fileno()).st_blocks * 512
            restored_allocated = os.fstat(restored.fileno()).st_blocks * 512
        free_after = os.statvfs(root).f_bavail * os.statvfs(root).f_frsize
        return {"logical": len(payload), "compressed": compressed, "verified": 1,
                "source_allocated": source_allocated,
                "compressed_allocated": compressed_allocated,
                "restored_allocated": restored_allocated,
                "free_before": free_before, "free_during": free_during,
                "free_after": free_after}
