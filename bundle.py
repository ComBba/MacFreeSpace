"""Standalone archives for isolated tests. Originals cannot be deleted or replaced."""
from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

LIMIT = 1_000_000_000
CHUNK = 1024 * 1024
MAX_FILES = 1000
MANIFEST_LIMIT = 1024 * 1024


class BundleError(ValueError):
    """The safety contract was not met."""


def _name(value: str) -> str:
    parts = PurePosixPath(value).parts
    if (not value or value.startswith('/') or '\\' in value or '\x00' in value
            or any(p in ('', '.', '..') for p in value.split('/'))
            or str(PurePosixPath(value)) != value or not parts):
        raise BundleError('Unsafe relative path')
    return value


def _directory(path: Path, private: bool = False) -> int:
    """Open every ancestor of an absolute path without following symbolic links."""
    path = Path(os.path.abspath(path))
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            new = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = new
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or (private and stat.S_IMODE(info.st_mode) != 0o700):
            raise BundleError('A directory owned by the current user is required, with mode 0700 for private operations')
        return fd
    except BaseException:
        os.close(fd)
        raise


def _open(root: int, name: str) -> int:
    parts = _name(name).split('/')
    fd = os.dup(root)
    try:
        for part in parts[:-1]:
            new = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = new
        return os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    finally:
        os.close(fd)


def _has_xattrs(fd: int) -> bool:
    if sys.platform == 'darwin':
        libc = ctypes.CDLL(None, use_errno=True)
        libc.flistxattr.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        libc.flistxattr.restype = ctypes.c_ssize_t
        size = libc.flistxattr(fd, None, 0, 0)
        if size < 0:
            raise BundleError('Unable to list extended attributes')
        return size != 0
    attribute = 'listxattr'
    return bool(getattr(os, attribute)(fd))


def _xattrs(fd: int) -> dict[str, str]:
    if sys.platform != 'darwin':
        attribute = 'listxattr'
        getter = 'getxattr'
        return {name: base64.b64encode(getattr(os, getter)(fd, name)).decode()
                for name in getattr(os, attribute)(fd)}
    libc = ctypes.CDLL(None, use_errno=True)
    size = libc.flistxattr(fd, None, 0, 0)
    if size < 0:
        raise BundleError('Unable to list output extended attributes')
    buffer = ctypes.create_string_buffer(size)
    if libc.flistxattr(fd, buffer, size, 0) != size:
        raise BundleError('Output extended attributes changed')
    result: dict[str, str] = {}
    for name in filter(None, buffer.raw.split(b'\0')):
        length = libc.fgetxattr(fd, name, None, 0, 0, 0)
        if not 0 <= length <= 65536:
            raise BundleError('Unsupported extended attribute size')
        value = ctypes.create_string_buffer(length)
        if libc.fgetxattr(fd, name, value, length, 0, 0) != length:
            raise BundleError('Unable to read an extended attribute')
        result[name.decode()] = base64.b64encode(value.raw).decode()
    return result


def _set_xattrs(fd: int, values: dict[str, str]) -> None:
    for name, encoded in values.items():
        value = base64.b64decode(encoded, validate=True)
        if sys.platform == 'darwin':
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.fsetxattr(fd, name.encode(), value, len(value), 0, 0) != 0:
                raise BundleError('Unable to restore an extended attribute')
        else:
            attribute = 'setxattr'
            getattr(os, attribute)(fd, name, value)


def _metadata(fd: int) -> dict[str, Any]:
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1 or info.st_size > LIMIT
            or stat.S_IMODE(info.st_mode) & 0o7000 or getattr(info, 'st_flags', 0)):
        raise BundleError('File must be regular, owned by the current user, have one link and supported attributes')
    attrs = _xattrs(fd)
    if any('acl' in name.lower() for name in attrs):
        raise BundleError('ACL extended attributes are unsupported')
    if sys.platform == 'darwin':
        libc = ctypes.CDLL(None, use_errno=True)
        libc.acl_get_fd_np.argtypes = [ctypes.c_int, ctypes.c_int]
        libc.acl_get_fd_np.restype = ctypes.c_void_p
        libc.acl_get_entry.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        libc.acl_free.argtypes = [ctypes.c_void_p]
        acl = libc.acl_get_fd_np(fd, 0x100)
        if not acl:
            if ctypes.get_errno() != 2:
                raise BundleError('Unable to read the ACL')
        else:
            try:
                entry = ctypes.c_void_p()
                result = libc.acl_get_entry(acl, 0, ctypes.byref(entry))
                if result != 0:
                    if ctypes.get_errno() != 22:
                        raise BundleError('Unable to determine the ACL')
                else:
                    raise BundleError('Files with ACLs are excluded because ACL preservation is unsupported')
            finally:
                libc.acl_free(acl)
    elif not sys.platform.startswith('linux'):
        raise BundleError('This operating system cannot verify the absence of an ACL')
    return {'size': info.st_size, 'mode': stat.S_IMODE(info.st_mode), 'mtime_ns': info.st_mtime_ns, 'xattrs': attrs}


def _fingerprint(fd: int) -> tuple[int, ...]:
    s = os.fstat(fd)
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _space(fd: int, required: int) -> None:
    s = os.fstatvfs(fd)
    if s.f_bavail * s.f_frsize < required:
        raise BundleError('Insufficient additional free space')


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()


def _manifest(z: zipfile.ZipFile) -> dict[str, Any]:
    items = z.infolist()
    if len(items) > MAX_FILES + 1 or len({i.filename for i in items}) != len(items):
        raise BundleError('Duplicate entries or too many entries')
    mi = z.getinfo('manifest.json')
    if mi.file_size > MANIFEST_LIMIT:
        raise BundleError('Manifest exceeds its size limit')
    raw = z.read(mi)
    envelope = json.loads(raw)
    m = envelope['manifest']
    if hashlib.sha256(_json(m)).hexdigest() != envelope['sha256']:
        raise BundleError('Manifest integrity check failed')
    if m['format'] != 'disk-space-fixture' or m['version'] != 1 or m['metadata'] != 'mode+mtime_ns+xattrs; acl=empty':
        raise BundleError('Unsupported format')
    files = m['files']
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise BundleError('File count is out of range')
    names: set[str] = set()
    blobs: dict[str, int] = {}
    total = 0
    for f in files:
        name = _name(f['path'])
        if name in names or any(name.startswith(n + '/') or n.startswith(name + '/') for n in names):
            raise BundleError('Restore paths conflict')
        names.add(name)
        if not isinstance(f['xattrs'], dict) or len(_json(f['xattrs'])) > 100000:
            raise BundleError('Extended attribute manifest exceeds its size limit')
        for key, value in f['xattrs'].items():
            if not isinstance(key, str) or '\x00' in key or 'acl' in key.lower():
                raise BundleError('Unsupported extended attribute name')
            base64.b64decode(value, validate=True)
        digest = f['sha256']
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise BundleError('Invalid hash format')
        if (type(f['size']) is not int or not 0 <= f['size'] <= LIMIT
                or type(f['mode']) is not int or not 0 <= f['mode'] <= 0o777
                or type(f['mtime_ns']) is not int or f['mtime_ns'] < 0):
            raise BundleError('Metadata is out of range')
        total += f['size']
        if digest in blobs and blobs[digest] != f['size']:
            raise BundleError('Identical content hashes have different sizes')
        blobs[digest] = f['size']
    if total > LIMIT:
        raise BundleError('Total restore size exceeds its limit')
    if {i.filename for i in items} != {'manifest.json'} | {'blobs/' + h for h in blobs}:
        raise BundleError('Archive entries do not match the manifest')
    for i in items:
        if (i.flag_bits & 1 or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_ZSTANDARD)
                or stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG)):
            raise BundleError('Archive contains a link, special file, encrypted entry or unsupported compression')
        if i.filename != 'manifest.json' and i.file_size != blobs[i.filename[6:]]:
            raise BundleError('Content size mismatch')
    return m


def _archive(path: Path) -> Any:
    parent = _directory(path.parent)
    try:
        fd = _open(parent, path.name)
    finally:
        os.close(parent)
    try:
        _metadata(fd)
        if os.fstat(fd).st_size > LIMIT:
            raise BundleError('Archive exceeds its size limit')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def verify(archive: Path) -> dict[str, Any]:
    with _archive(archive) as stream, zipfile.ZipFile(stream) as z:
        m = _manifest(z)
        checked: set[str] = set()
        for f in m['files']:
            digest = f['sha256']
            if digest in checked:
                continue
            checked.add(digest)
            h = hashlib.sha256()
            count = 0
            with z.open('blobs/' + digest) as blob:
                while chunk := blob.read(CHUNK):
                    count += len(chunk)
                    if count > f['size']:
                        raise BundleError('Extraction exceeds its size limit')
                    h.update(chunk)
            if count != f['size'] or h.hexdigest() != digest:
                raise BundleError('Content integrity check failed')
        return m


def restore(archive: Path, destination: Path) -> dict[str, Any]:
    # Reject existing paths, including empty directories. Keep partial restores for review after interruption.
    parent = _directory(destination.parent, private=True)
    try:
        with _archive(archive) as stream, zipfile.ZipFile(stream) as z:
            m = _manifest(z)
            _space(parent, sum(f['size'] for f in m['files']) + 16 * CHUNK)
            os.mkdir(destination.name, 0o700, dir_fd=parent)
            root = os.open(destination.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            try:
                for f in m['files']:
                    fd = os.dup(root)
                    try:
                        parts = f['path'].split('/')
                        for part in parts[:-1]:
                            try:
                                os.mkdir(part, 0o700, dir_fd=fd)
                            except FileExistsError:
                                pass
                            new = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                            os.close(fd)
                            fd = new
                        out = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
                        with os.fdopen(out, 'wb') as writer, z.open('blobs/' + f['sha256']) as blob:
                            count = 0
                            h = hashlib.sha256()
                            while chunk := blob.read(CHUNK):
                                count += len(chunk)
                                if count > f['size']:
                                    raise BundleError('Restored content exceeds its expected size')
                                writer.write(chunk)
                                h.update(chunk)
                            if count != f['size'] or h.hexdigest() != f['sha256']:
                                raise BundleError('Restored content does not match')
                            writer.flush()
                            _set_xattrs(writer.fileno(), f['xattrs'])
                            os.fchmod(writer.fileno(), f['mode'])
                            os.utime(writer.fileno(), ns=(f['mtime_ns'], f['mtime_ns']))
                            os.fsync(writer.fileno())
                            if _metadata(writer.fileno()) != {k: f[k] for k in ('size', 'mode', 'mtime_ns', 'xattrs')}:
                                raise BundleError('Restored metadata does not match')
                    finally:
                        os.close(fd)
            finally:
                os.close(root)
            return {'restored_files': len(m['files']), 'source_removed': False}
    finally:
        os.close(parent)


def create(root: Path, names: list[str], archive: Path, *, fixture: bool = False) -> dict[str, Any]:
    if not fixture:
        raise BundleError('Explicitly identify test fixtures. Processing real user data is not authorized')
    if not 1 <= len(names) <= MAX_FILES or len(set(names)) != len(names):
        raise BundleError('File list is out of range or contains duplicates')
    for name in names:
        _name(name)
    source = _directory(root, private=True)
    parent = _directory(archive.parent, private=True)
    temporary: str | None = None
    try:
        snapshots: dict[str, tuple[int, ...]] = {}
        total = 0
        device = os.fstat(source).st_dev
        for name in names:
            fd = _open(source, name)
            try:
                total += _metadata(fd)['size']
                if os.fstat(fd).st_dev != device:
                    raise BundleError('Source files on another volume are unsupported')
                snapshots[name] = _fingerprint(fd)
            finally:
                os.close(fd)
        if total > LIMIT:
            raise BundleError('Total source size exceeds the 1 GB limit')
        if 2 * total + 32 * CHUNK > LIMIT:
            raise BundleError('Archive, restore and reserve space exceed the 1 GB workspace limit')
        _space(parent, 3 * total + 32 * CHUNK)
        fd, temporary = tempfile.mkstemp(prefix='.bundle-', dir=archive.parent)
        files: list[dict[str, Any]] = []
        seen: set[str] = set()
        with os.fdopen(fd, 'w+b') as stream, zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_ZSTANDARD, compresslevel=3) as z:
            for name in names:
                inp = _open(source, name)
                with os.fdopen(inp, 'rb') as reader:
                    metadata = _metadata(reader.fileno())
                    if _fingerprint(reader.fileno()) != snapshots[name]:
                        raise BundleError('Source file changed')
                    h = hashlib.sha256()
                    hashed = 0
                    while chunk := reader.read(CHUNK):
                        hashed += len(chunk)
                        if hashed > metadata['size']:
                            raise BundleError('Source file grew while hashing')
                        h.update(chunk)
                    digest = h.hexdigest()
                    reader.seek(0)
                    if digest not in seen:
                        with z.open('blobs/' + digest, 'w') as writer:
                            count = 0
                            while chunk := reader.read(CHUNK):
                                count += len(chunk)
                                if count > metadata['size']:
                                    raise BundleError('Source file grew')
                                writer.write(chunk)
                        seen.add(digest)
                    if _fingerprint(reader.fileno()) != snapshots[name]:
                        raise BundleError('Source file changed')
                    files.append({'path': name, 'sha256': digest, **metadata})
            m = {'format': 'disk-space-fixture', 'version': 1,
                 'metadata': 'mode+mtime_ns+xattrs; acl=empty', 'files': files}
            raw = _json({'manifest': m, 'sha256': hashlib.sha256(_json(m)).hexdigest()})
            if len(raw) > MANIFEST_LIMIT:
                raise BundleError('Manifest exceeds its size limit')
            z.writestr('manifest.json', raw)
        temporary_path = Path(temporary)
        if temporary_path.stat().st_size > LIMIT:
            raise BundleError('Archive exceeds its size limit')
        command = [sys.executable, '-B', str(Path(__file__).absolute())]
        subprocess.run(command + ['verify', str(temporary_path)], check=True, capture_output=True)
        with tempfile.TemporaryDirectory(prefix='.bundle-check-', dir=archive.parent) as scratch:
            restored = Path(scratch) / 'restored'
            subprocess.run(command + ['restore', str(temporary_path), str(restored)], check=True, capture_output=True)
            restored_allocated = sum(p.stat().st_blocks * 512 for p in restored.rglob('*') if p.is_file())
        for name in names:
            fd = _open(source, name)
            try:
                if _fingerprint(fd) != snapshots[name]:
                    raise BundleError('Source file changed during final verification')
            finally:
                os.close(fd)
        # Link creation fails if the destination exists and leaves existing files in place.
        os.link(temporary, archive.name, dst_dir_fd=parent, follow_symlinks=False)
        s = temporary_path.stat()
        return {'files': len(files), 'unique_blobs': len(seen), 'source_logical_bytes': total,
                'archive_logical_bytes': s.st_size, 'archive_allocated_bytes': s.st_blocks * 512,
                'verification_restore_allocated_bytes': restored_allocated,
                'source_removed': False, 'reclaimed_bytes': 0, 'fresh_process_verified': True}
    finally:
        if temporary is not None:
            os.unlink(temporary)
        os.close(source)
        os.close(parent)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('create')
    c.add_argument('--fixture-only', action='store_true', required=True)
    c.add_argument('root', type=Path)
    c.add_argument('archive', type=Path)
    c.add_argument('files', nargs='+')
    v = sub.add_parser('verify')
    v.add_argument('archive', type=Path)
    r = sub.add_parser('restore')
    r.add_argument('archive', type=Path)
    r.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'create':
            result = create(args.root, args.files, args.archive, fixture=args.fixture_only)
        elif args.command == 'verify':
            result = {'verified_files': len(verify(args.archive)['files'])}
        else:
            result = restore(args.archive, args.destination)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print('Blocked: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
