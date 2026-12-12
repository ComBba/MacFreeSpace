import AppKit

func drawIcon(pixels: Int) throws -> Data {
    guard let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels,
                                       bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                       isPlanar: false, colorSpaceName: .deviceRGB,
                                       bytesPerRow: 0, bitsPerPixel: 0),
          let context = NSGraphicsContext(bitmapImageRep: bitmap) else {
        throw NSError(domain: "Icon", code: 1)
    }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = context
    defer { NSGraphicsContext.restoreGraphicsState() }
    context.imageInterpolation = .high
    let scale = CGFloat(pixels) / 1024
    let transform = NSAffineTransform()
    transform.scale(by: scale)
    transform.concat()
    let bounds = NSRect(x: 100, y: 100, width: 824, height: 824)
    let tile = NSBezierPath(roundedRect: bounds, xRadius: 185, yRadius: 185)
    let shadow = NSShadow()
    shadow.shadowColor = NSColor.black.withAlphaComponent(0.15)
    shadow.shadowOffset = NSSize(width: 0, height: -12)
    shadow.shadowBlurRadius = 22
    NSGraphicsContext.saveGraphicsState()
    shadow.set()
    NSColor(calibratedRed: 0.015, green: 0.35, blue: 0.30, alpha: 1).setFill()
    tile.fill()
    NSGraphicsContext.restoreGraphicsState()
    NSGradient(starting: NSColor(calibratedRed: 0.025, green: 0.40, blue: 0.34, alpha: 1),
               ending: NSColor(calibratedRed: 0.012, green: 0.30, blue: 0.26, alpha: 1))?
        .draw(in: tile, angle: 90)
    NSColor.white.withAlphaComponent(0.12).setStroke()
    tile.lineWidth = 2
    tile.stroke()
    let mark = NSAffineTransform()
    mark.translateX(by: 512, yBy: 512)
    mark.rotate(byDegrees: -24)
    mark.concat()
    let heights: [CGFloat] = [294, 471, 353]
    for index in heights.indices {
        let width: CGFloat = 88
        let rect = NSRect(x: CGFloat(index - 1) * 162 - width / 2,
                          y: -heights[index] / 2, width: width, height: heights[index])
        let capsule = NSBezierPath(roundedRect: rect, xRadius: width / 2, yRadius: width / 2)
        NSColor.white.withAlphaComponent(1 - CGFloat(index) * 0.18).setFill()
        capsule.fill()
    }
    guard let png = bitmap.representation(using: .png, properties: [:]) else {
        throw NSError(domain: "Icon", code: 2)
    }
    return png
}

do {
    guard CommandLine.arguments.count == 2 else {
        throw NSError(domain: "Icon", code: 3, userInfo: [NSLocalizedDescriptionKey: "사용법: swift Desktop/Icon.swift 새경로.iconset"])
    }
    let destination = URL(fileURLWithPath: CommandLine.arguments[1]).standardizedFileURL
    guard destination.pathExtension == "iconset" else {
        throw NSError(domain: "Icon", code: 4, userInfo: [NSLocalizedDescriptionKey: ".iconset 경로가 필요합니다."])
    }
    let manager = FileManager.default
    if (try? manager.attributesOfItem(atPath: destination.path)) != nil {
        throw NSError(domain: "Icon", code: 5, userInfo: [NSLocalizedDescriptionKey: "기존 경로는 변경하지 않습니다."])
    }
    try manager.createDirectory(at: destination, withIntermediateDirectories: false)
    for points in [16, 32, 128, 256, 512] {
        for scale in [1, 2] {
            let suffix = scale == 2 ? "@2x" : ""
            let file = destination.appendingPathComponent("icon_\(points)x\(points)\(suffix).png")
            try drawIcon(pixels: points * scale).write(to: file, options: .withoutOverwriting)
        }
    }
    print(destination.path)
} catch {
    fputs("Icon generation failed: \(error.localizedDescription)\n", stderr)
    exit(1)
}
