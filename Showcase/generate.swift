import AppKit
import Foundation
import ImageIO
import UniformTypeIdentifiers

enum ShowcaseError: Error {
    case usage, missingApp, renderFailed(Int32), invalidImage, encodingFailed
}

let manager = FileManager.default
let showcase = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
let repository = showcase.deletingLastPathComponent()
let arguments = CommandLine.arguments
guard arguments.count == 2 else {
    fputs("Usage: swift Showcase/generate.swift /path/to/DiskSpace.app\n", stderr)
    throw ShowcaseError.usage
}
let app = URL(fileURLWithPath: arguments[1]).standardizedFileURL
let executable = app.appendingPathComponent("Contents/MacOS/DiskSpace")
guard manager.isExecutableFile(atPath: executable.path) else { throw ShowcaseError.missingApp }
let temporary = manager.temporaryDirectory.appendingPathComponent("disk-space-showcase-" + UUID().uuidString, isDirectory: true)
try manager.createDirectory(at: temporary, withIntermediateDirectories: false)
defer { try? manager.removeItem(at: temporary) }

func capture(_ name: String, category: String, dark: Bool = false) throws -> URL {
    let output = temporary.appendingPathComponent(name + ".png")
    let task = Process()
    task.executableURL = executable
    task.currentDirectoryURL = repository
    task.arguments = [
        "--english", "--fixture", repository.appendingPathComponent("Desktop/example.json").path,
        "--category", category, "--width", "1180", "--height", "780",
        "--render", output.path
    ] + (dark ? ["--dark"] : []) + (name == "tools" ? ["--tools"] : [])
    try task.run()
    task.waitUntilExit()
    guard task.terminationStatus == 0 else { throw ShowcaseError.renderFailed(task.terminationStatus) }
    return output
}

func image(at url: URL) throws -> CGImage {
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw ShowcaseError.invalidImage
    }
    return image
}

func publish(_ source: URL, named name: String) throws {
    try Data(contentsOf: source).write(to: showcase.appendingPathComponent(name), options: .atomic)
}

let cache = try capture("cache", category: "app-cache")
let builds = try capture("builds", category: "ci")
let downloads = try capture("downloads", category: "downloads")
let backups = try capture("backups", category: "backups")
let dark = try capture("dark", category: "backups", dark: true)
try publish(cache, named: "dashboard-light.png")
try publish(dark, named: "dashboard-dark.png")
try publish(backups, named: "protected-backups.png")

try publish(capture("tools", category: "app-cache"), named: "cleanup-tools.png")
let frames = [cache, builds, downloads, backups]
let gifData = NSMutableData()
guard let destination = CGImageDestinationCreateWithData(gifData, UTType.gif.identifier as CFString, frames.count, nil) else {
    throw ShowcaseError.encodingFailed
}
CGImageDestinationSetProperties(destination, [
    kCGImagePropertyGIFDictionary: [kCGImagePropertyGIFLoopCount: 0]
] as CFDictionary)
for frame in frames {
    CGImageDestinationAddImage(destination, try image(at: frame), [
        kCGImagePropertyGIFDictionary: [kCGImagePropertyGIFDelayTime: 3.2]
    ] as CFDictionary)
}
guard CGImageDestinationFinalize(destination) else { throw ShowcaseError.encodingFailed }
try (gifData as Data).write(to: showcase.appendingPathComponent("guided-review.gif"), options: .atomic)

let iconset = app.deletingLastPathComponent().appendingPathComponent("DiskSpace.iconset/icon_256x256@2x.png")
if manager.fileExists(atPath: iconset.path) {
    try publish(iconset, named: "app-icon.png")
} else {
    let iconURL = app.appendingPathComponent("Contents/Resources/DiskSpace.icns")
    guard let icon = NSImage(contentsOf: iconURL) else { throw ShowcaseError.invalidImage }
    let dimensions = NSRect(x: 0, y: 0, width: 512, height: 512)
    guard let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 512, pixelsHigh: 512,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0),
        let context = NSGraphicsContext(bitmapImageRep: bitmap) else { throw ShowcaseError.encodingFailed }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = context
    icon.draw(in: dimensions)
    NSGraphicsContext.restoreGraphicsState()
    guard let png = bitmap.representation(using: .png, properties: [:]) else { throw ShowcaseError.encodingFailed }
    try png.write(to: showcase.appendingPathComponent("app-icon.png"), options: .atomic)
}

for name in ["app-icon.png", "dashboard-light.png", "dashboard-dark.png", "protected-backups.png", "cleanup-tools.png", "guided-review.gif"] {
    let url = showcase.appendingPathComponent(name)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any] else {
        throw ShowcaseError.invalidImage
    }
    let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
    print("\(name) · \(properties[kCGImagePropertyPixelWidth] ?? "?") × \(properties[kCGImagePropertyPixelHeight] ?? "?") · \(CGImageSourceGetCount(source)) frame(s) · \(size) bytes")
}
