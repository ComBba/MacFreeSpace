import AppKit
import Foundation
import Darwin

@main struct DuplicateReviewTests {
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString).resolvingSymlinksInPath()
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: root) }
        let keep = root.appendingPathComponent("keep.txt")
        let other = root.appendingPathComponent("copy.txt")
        func reset() throws {
            if fm.fileExists(atPath: other.path) { try fm.removeItem(at: other) }
            try Data("A duplicate for an isolated test.\n".utf8).write(to: keep)
            try Data("A duplicate for an isolated test.\n".utf8).write(to: other)
        }
        var checks = 0
        func check(_ value: Bool) { precondition(value); checks += 1 }
        func rejects(_ action: () throws -> Void) {
            do { try action(); preconditionFailure("Unsafe input accepted") }
            catch { checks += 1 }
        }
        try reset()
        let pair = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        check(pair.bytes > 0)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: keep, root: root) }
        try Data("different".utf8).write(to: other)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try Data(repeating: 65, count: Int(pair.bytes)).write(to: other)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try reset()
        var moved = false
        rejects { _ = try pair.moveToTrash(confirmed: false, mover: { url in moved = true; return url }) }
        check(!moved)
        let changed = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        try Data("changed".utf8).write(to: other)
        rejects { _ = try changed.moveToTrash(confirmed: true, mover: { url in moved = true; return url }) }
        check(!moved)
        try reset()
        let changedKeeper = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        try Data("keeper changed".utf8).write(to: keep)
        rejects { _ = try changedKeeper.moveToTrash(confirmed: true, mover: { url in moved = true; return url }) }
        check(!moved)
        try reset()
        try fm.removeItem(at: other)
        try fm.createSymbolicLink(at: other, withDestinationURL: keep)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try fm.removeItem(at: other)
        try fm.linkItem(at: keep, to: other)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try reset()
        try fm.setAttributes([.posixPermissions: 0o600], ofItemAtPath: other.path)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try reset()
        let outside = root.appendingPathComponent("sub")
        try fm.createDirectory(at: outside, withIntermediateDirectories: false)
        let nested = outside.appendingPathComponent("copy.txt")
        try Data(contentsOf: keep).write(to: nested)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: nested, root: root) }
        let executable = root.appendingPathComponent("copy.sh")
        try Data(contentsOf: keep).write(to: executable)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: executable, root: root) }
        let empty = root.appendingPathComponent("empty.txt")
        try Data().write(to: empty)
        rejects { _ = try DuplicatePair.inspect(keeper: empty, discard: other, root: root) }
        let marker = Data("different attribute".utf8)
        try marker.withUnsafeBytes { raw in
            guard setxattr(other.path, "com.example.diskspace-test", raw.baseAddress, raw.count, 0, 0) == 0 else {
                throw CocoaError(.fileWriteUnknown)
            }
        }
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        try reset()
        let providerMarker = Data([1])
        for url in [keep, other] {
            let result = providerMarker.withUnsafeBytes { setxattr(url.path, "com.apple.fileprovider.test", $0.baseAddress, $0.count, 0, 0) }
            check(result == 0)
        }
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: other, root: root) }
        check(removexattr(keep.path, "com.apple.fileprovider.test", 0) == 0)
        try reset()
        let replaced = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        try fm.removeItem(at: other)
        try Data(contentsOf: keep).write(to: other)
        rejects { _ = try replaced.moveToTrash(confirmed: true, mover: { url in moved = true; return url }) }
        check(!moved)
        let oversized = root.appendingPathComponent("large.txt")
        let largeFD = Darwin.open(oversized.path, O_CREAT | O_EXCL | O_WRONLY, 0o600)
        guard largeFD >= 0 else { throw CocoaError(.fileWriteUnknown) }
        check(ftruncate(largeFD, 513 * 1024 * 1024) == 0)
        close(largeFD)
        rejects { _ = try DuplicatePair.inspect(keeper: oversized, discard: other, root: root) }
        let hidden = root.appendingPathComponent(".hidden.txt")
        try Data(contentsOf: keep).write(to: hidden)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: hidden, root: root) }
        let directory = root.appendingPathComponent("directory.txt")
        try fm.createDirectory(at: directory, withIntermediateDirectories: false)
        rejects { _ = try DuplicatePair.inspect(keeper: keep, discard: directory, root: root) }
        let linkRoot = root.appendingPathComponent("alias")
        try fm.createSymbolicLink(at: linkRoot, withDestinationURL: root)
        rejects { _ = try DuplicatePair.inspect(keeper: linkRoot.appendingPathComponent("keep.txt"), discard: linkRoot.appendingPathComponent("copy.txt"), root: linkRoot) }
        let failing = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        rejects { _ = try failing.moveToTrash(confirmed: true, mover: { _ in throw CocoaError(.fileWriteNoPermission) }) }
        check(fm.fileExists(atPath: keep.path) && fm.fileExists(atPath: other.path))
        let approved = try DuplicatePair.inspect(keeper: keep, discard: other, root: root)
        let mockTrash = root.appendingPathComponent("mock-trash.txt")
        _ = try approved.moveToTrash(confirmed: true, mover: { url in
            check(url == other)
            try fm.moveItem(at: url, to: mockTrash)
            return mockTrash
        })
        check(fm.fileExists(atPath: keep.path))
        check(!fm.fileExists(atPath: other.path))
        check(try Data(contentsOf: keep) == Data(contentsOf: mockTrash))
        rejects { _ = try approved.moveToTrash(confirmed: true, mover: { url in moved = true; return url }) }
        print("PASS: \(checks) duplicate review checks; no actual Trash operation")
    }
}
