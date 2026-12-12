"""격리 시험용 독립 아카이브. 원본 삭제와 교체 기능은 제공하지 않는다."""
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
    """안전 계약을 충족하지 못했다."""


def _name(value: str) -> str:
    parts = PurePosixPath(value).parts
    if (not value or value.startswith('/') or '\\' in value or '\x00' in value
            or any(p in ('', '.', '..') for p in value.split('/'))
            or str(PurePosixPath(value)) != value or not parts):
        raise BundleError('안전하지 않은 상대경로')
    return value


def _directory(path: Path, private: bool = False) -> int:
    """절대 경로의 모든 조상을 nofollow 핸들로 연다."""
    path = Path(os.path.abspath(path))
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            new = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = new
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or (private and stat.S_IMODE(info.st_mode) != 0o700):
            raise BundleError('현재 소유자의 전용 0700 디렉터리가 필요함')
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
            raise BundleError('확장 속성 조회 실패')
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
        raise BundleError('생성물 확장 속성 조회 실패')
    buffer = ctypes.create_string_buffer(size)
    if libc.flistxattr(fd, buffer, size, 0) != size:
        raise BundleError('생성물 확장 속성 변경 감지')
    result: dict[str, str] = {}
    for name in filter(None, buffer.raw.split(b'\0')):
        length = libc.fgetxattr(fd, name, None, 0, 0, 0)
        if not 0 <= length <= 65536:
            raise BundleError('확장 속성 크기 미지원')
        value = ctypes.create_string_buffer(length)
        if libc.fgetxattr(fd, name, value, length, 0, 0) != length:
            raise BundleError('확장 속성 읽기 실패')
        result[name.decode()] = base64.b64encode(value.raw).decode()
    return result


def _set_xattrs(fd: int, values: dict[str, str]) -> None:
    for name, encoded in values.items():
        value = base64.b64decode(encoded, validate=True)
        if sys.platform == 'darwin':
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.fsetxattr(fd, name.encode(), value, len(value), 0, 0) != 0:
                raise BundleError('확장 속성 복원 실패')
        else:
            attribute = 'setxattr'
            getattr(os, attribute)(fd, name, value)


def _metadata(fd: int) -> dict[str, Any]:
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1 or info.st_size > LIMIT
            or stat.S_IMODE(info.st_mode) & 0o7000 or getattr(info, 'st_flags', 0)):
        raise BundleError('일반 파일·단일 소유자·단일 링크·지원 속성 조건 불충족')
    attrs = _xattrs(fd)
    if any('acl' in name.lower() for name in attrs):
        raise BundleError('ACL 확장 속성 미지원')
    if sys.platform == 'darwin':
        libc = ctypes.CDLL(None, use_errno=True)
        libc.acl_get_fd_np.argtypes = [ctypes.c_int, ctypes.c_int]
        libc.acl_get_fd_np.restype = ctypes.c_void_p
        libc.acl_get_entry.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        libc.acl_free.argtypes = [ctypes.c_void_p]
        acl = libc.acl_get_fd_np(fd, 0x100)
        if not acl:
            if ctypes.get_errno() != 2:
                raise BundleError('ACL 조회 실패')
        else:
            try:
                entry = ctypes.c_void_p()
                result = libc.acl_get_entry(acl, 0, ctypes.byref(entry))
                if result != 0:
                    if ctypes.get_errno() != 22:
                        raise BundleError('ACL 조회 불확실')
                else:
                    raise BundleError('ACL이 있는 파일은 보존 미지원으로 제외')
            finally:
                libc.acl_free(acl)
    elif not sys.platform.startswith('linux'):
        raise BundleError('ACL 부재 검증을 지원하지 않는 운영체제')
    return {'size': info.st_size, 'mode': stat.S_IMODE(info.st_mode), 'mtime_ns': info.st_mtime_ns, 'xattrs': attrs}


def _fingerprint(fd: int) -> tuple[int, ...]:
    s = os.fstat(fd)
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _space(fd: int, required: int) -> None:
    s = os.fstatvfs(fd)
    if s.f_bavail * s.f_frsize < required:
        raise BundleError('필요한 추가 공간 부족')


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()


def _manifest(z: zipfile.ZipFile) -> dict[str, Any]:
    items = z.infolist()
    if len(items) > MAX_FILES + 1 or len({i.filename for i in items}) != len(items):
        raise BundleError('중복 항목 또는 항목 수 초과')
    mi = z.getinfo('manifest.json')
    if mi.file_size > MANIFEST_LIMIT:
        raise BundleError('명세 한도 초과')
    raw = z.read(mi)
    envelope = json.loads(raw)
    m = envelope['manifest']
    if hashlib.sha256(_json(m)).hexdigest() != envelope['sha256']:
        raise BundleError('명세 무결성 실패')
    if m['format'] != 'disk-space-fixture' or m['version'] != 1 or m['metadata'] != 'mode+mtime_ns+xattrs; acl=empty':
        raise BundleError('지원하지 않는 형식')
    files = m['files']
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise BundleError('파일 수 범위 오류')
    names: set[str] = set()
    blobs: dict[str, int] = {}
    total = 0
    for f in files:
        name = _name(f['path'])
        if name in names or any(name.startswith(n + '/') or n.startswith(name + '/') for n in names):
            raise BundleError('복원 경로 충돌')
        names.add(name)
        if not isinstance(f['xattrs'], dict) or len(_json(f['xattrs'])) > 100000:
            raise BundleError('확장 속성 명세 한도 초과')
        for key, value in f['xattrs'].items():
            if not isinstance(key, str) or '\x00' in key or 'acl' in key.lower():
                raise BundleError('확장 속성 이름 미지원')
            base64.b64decode(value, validate=True)
        digest = f['sha256']
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise BundleError('해시 형식 오류')
        if (type(f['size']) is not int or not 0 <= f['size'] <= LIMIT
                or type(f['mode']) is not int or not 0 <= f['mode'] <= 0o777
                or type(f['mtime_ns']) is not int or f['mtime_ns'] < 0):
            raise BundleError('메타데이터 범위 오류')
        total += f['size']
        if digest in blobs and blobs[digest] != f['size']:
            raise BundleError('중복 내용 크기 불일치')
        blobs[digest] = f['size']
    if total > LIMIT:
        raise BundleError('복원 전체 크기 한도 초과')
    if {i.filename for i in items} != {'manifest.json'} | {'blobs/' + h for h in blobs}:
        raise BundleError('명세와 실제 항목 불일치')
    for i in items:
        if (i.flag_bits & 1 or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_ZSTANDARD)
                or stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG)):
            raise BundleError('링크·특수·암호화·미지원 압축 항목')
        if i.filename != 'manifest.json' and i.file_size != blobs[i.filename[6:]]:
            raise BundleError('내용 크기 불일치')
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
            raise BundleError('아카이브 크기 한도 초과')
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
                        raise BundleError('추출 한도 초과')
                    h.update(chunk)
            if count != f['size'] or h.hexdigest() != digest:
                raise BundleError('내용 무결성 실패')
        return m


def restore(archive: Path, destination: Path) -> dict[str, Any]:
    # 기존 경로는 빈 디렉터리라도 거부한다. 중단 시 부분 복원은 남겨 재검토한다.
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
                                    raise BundleError('복원 크기 초과')
                                writer.write(chunk)
                                h.update(chunk)
                            if count != f['size'] or h.hexdigest() != f['sha256']:
                                raise BundleError('복원 내용 불일치')
                            writer.flush()
                            _set_xattrs(writer.fileno(), f['xattrs'])
                            os.fchmod(writer.fileno(), f['mode'])
                            os.utime(writer.fileno(), ns=(f['mtime_ns'], f['mtime_ns']))
                            os.fsync(writer.fileno())
                            if _metadata(writer.fileno()) != {k: f[k] for k in ('size', 'mode', 'mtime_ns', 'xattrs')}:
                                raise BundleError('메타데이터 복원 불일치')
                    finally:
                        os.close(fd)
            finally:
                os.close(root)
            return {'restored_files': len(m['files']), 'source_removed': False}
    finally:
        os.close(parent)


def create(root: Path, names: list[str], archive: Path, *, fixture: bool = False) -> dict[str, Any]:
    if not fixture:
        raise BundleError('시험 자료임을 명시해야 함; 실사용 자료 처리 미승인')
    if not 1 <= len(names) <= MAX_FILES or len(set(names)) != len(names):
        raise BundleError('파일 목록 범위 또는 중복 오류')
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
                    raise BundleError('다른 볼륨 원본 미지원')
                snapshots[name] = _fingerprint(fd)
            finally:
                os.close(fd)
        if total > LIMIT:
            raise BundleError('1GB 전체 한도 초과')
        if 2 * total + 32 * CHUNK > LIMIT:
            raise BundleError('아카이브·복원·여유의 1GB 작업 공간 한도 초과')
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
                        raise BundleError('원본 변경 감지')
                    h = hashlib.sha256()
                    hashed = 0
                    while chunk := reader.read(CHUNK):
                        hashed += len(chunk)
                        if hashed > metadata['size']:
                            raise BundleError('해시 도중 원본 증가 감지')
                        h.update(chunk)
                    digest = h.hexdigest()
                    reader.seek(0)
                    if digest not in seen:
                        with z.open('blobs/' + digest, 'w') as writer:
                            count = 0
                            while chunk := reader.read(CHUNK):
                                count += len(chunk)
                                if count > metadata['size']:
                                    raise BundleError('원본 증가 감지')
                                writer.write(chunk)
                        seen.add(digest)
                    if _fingerprint(reader.fileno()) != snapshots[name]:
                        raise BundleError('원본 변경 감지')
                    files.append({'path': name, 'sha256': digest, **metadata})
            m = {'format': 'disk-space-fixture', 'version': 1,
                 'metadata': 'mode+mtime_ns+xattrs; acl=empty', 'files': files}
            raw = _json({'manifest': m, 'sha256': hashlib.sha256(_json(m)).hexdigest()})
            if len(raw) > MANIFEST_LIMIT:
                raise BundleError('명세 크기 초과')
            z.writestr('manifest.json', raw)
        temporary_path = Path(temporary)
        if temporary_path.stat().st_size > LIMIT:
            raise BundleError('아카이브 한도 초과')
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
                    raise BundleError('최종 원본 변경 감지')
            finally:
                os.close(fd)
        # link는 목적지 존재 시 실패하며 기존 파일을 교체하지 않는다.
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
        print('차단: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
