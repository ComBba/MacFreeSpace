import Foundation

@main
struct TrashIntegration {
    static func main() throws {
        guard CommandLine.arguments.dropFirst() == ["--temporary-pair"] else {
            print("Use --temporary-pair for a real Trash and restore test with two new files.")
            exit(2)
        }
        let fm = FileManager.default
        let id = UUID().uuidString
        let root = fm.temporaryDirectory.appendingPathComponent("disk-space-trash-" + id)
        try fm.createDirectory(at: root, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        let a = root.appendingPathComponent("keep-" + id + ".txt")
        let b = root.appendingPathComponent("copy-" + id + ".txt")
        let bytes = Data(id.utf8)
        for file in [a, b] { try bytes.write(to: file, options: .withoutOverwriting) }
        let pair = try DuplicatePair.inspect(keeper: a, discard: b, root: root)
        let target = try pair.moveToTrash(confirmed: true)
        guard !fm.fileExists(atPath: b.path), target.lastPathComponent == b.lastPathComponent,
              try Data(contentsOf: a) == bytes, try Data(contentsOf: target) == bytes else {
            throw CocoaError(.fileReadCorruptFile)
        }
        try fm.moveItem(at: target, to: b)
        guard try Data(contentsOf: b) == bytes else { throw CocoaError(.fileReadCorruptFile) }
        for file in [a, b] { try fm.removeItem(at: file) }
        try fm.removeItem(at: root)
        print("PASS: actual macOS Trash move, keeper unchanged, restored bytes verified")
    }
}
