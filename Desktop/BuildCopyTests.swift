import Foundation

@main
struct BuildCopyTests {
    static func main() throws {
        let fm = FileManager.default
        let base = try BuildCopy.canonical(fm.temporaryDirectory).appendingPathComponent(UUID().uuidString)
        let old = base.appendingPathComponent("disk-space-checks.xKy123")
        let new = base.appendingPathComponent("disk-space-checks.xKy456")
        for d in [base, old, new] {
            try fm.createDirectory(at: d, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        }
        defer { try? fm.removeItem(at: base) }
        let a = old.appendingPathComponent("contract")
        let b = new.appendingPathComponent("contract")
        let bytes = Data([0xcf, 0xfa, 0xed, 0xfe]) + Data("contract/ContractTests.swift".utf8) + Data(count: 150000)
        func write(_ file: URL, _ data: Data) throws {
            try data.write(to: file, options: .atomic)
            try fm.setAttributes([.posixPermissions: 0o755], ofItemAtPath: file.path)
        }
        func drafts() throws -> [BuildCopy] { try BuildCopy.scan(in: base) }
        func reject(_ action: () throws -> Void) {
            do { try action(); fatalError("expected refusal") } catch {}
        }
        try write(a, bytes)
        try write(b, bytes + Data([1]))
        var list = try drafts()
        precondition(list.isEmpty)
        try write(b, bytes)
        try fm.setAttributes([.modificationDate: Date(timeIntervalSinceNow: -3600)], ofItemAtPath: a.path)
        list = try drafts()
        precondition(list.count == 1 && list[0].remove.url == a && list[0].keep.url == b)
        try write(b, bytes)
        reject { try list[0].execute() }
        precondition(fm.fileExists(atPath: a.path))
        list = try drafts()
        try write(a, Data("user content".utf8))
        reject { try list[0].execute() }
        let preserved = try Data(contentsOf: a)
        precondition(preserved == Data("user content".utf8))
        try fm.removeItem(at: a)
        try fm.createSymbolicLink(at: a, withDestinationURL: b)
        list = try drafts()
        precondition(list.isEmpty)
        try fm.removeItem(at: a)
        try fm.linkItem(at: b, to: a)
        list = try drafts()
        precondition(list.isEmpty)
        try fm.removeItem(at: a)
        try write(a, bytes)
        try fm.setAttributes([.modificationDate: Date(timeIntervalSinceNow: -3600)], ofItemAtPath: a.path)
        list = try drafts()
        precondition(list.count == 1)
        let openFile = try FileHandle(forReadingFrom: a)
        reject { try list[0].execute() }
        try openFile.close()
        try list[0].execute()
        reject { try list[0].execute() }
        let saved = try Data(contentsOf: b)
        precondition(saved == bytes && !fm.fileExists(atPath: a.path))
        list = try drafts()
        precondition(list.isEmpty)
        print("PASS: isolated build copies, stale approvals, links, in-use files and replay")
    }
}
