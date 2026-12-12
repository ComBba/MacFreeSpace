import AppKit
import SwiftUI

final class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow?
    let model = Inspector()
    func applicationDidFinishLaunching(_ notification: Notification) {
        let rendering = argument("--render") != nil
        let width = CGFloat(min(1600, max(940, Int(argument("--width") ?? "") ?? 1120)))
        let height = CGFloat(min(1100, max(600, Int(argument("--height") ?? "") ?? 708)))
        let frame = NSRect(x: 0, y: 0, width: width, height: height)
        let view = NSHostingView(rootView: ContentView(model: model)
            .frame(width: rendering ? width : nil, height: rendering ? height : nil))
        let window = NSWindow(contentRect: frame, styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "Disk Space"
        if arguments.contains("--dark") { window.appearance = NSAppearance(named: .darkAqua) }
        else if rendering { window.appearance = NSAppearance(named: .aqua) }
        window.contentMinSize = NSSize(width: 940, height: 600)
        window.contentView = view; self.window = window
        if let path = argument("--render") {
            if FileManager.default.fileExists(atPath: path) {
                fputs("Render destination already exists\n", stderr); exit(2)
            }
            if let folder = argument("--inspect") {
                model.folder = URL(fileURLWithPath: folder)
                model.scan()
                if let delay = argument("--cancel-after").flatMap(Double.init) {
                    DispatchQueue.main.asyncAfter(deadline: .now() + max(0, delay)) { self.model.cancel() }
                }
                Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { timer in
                    if !self.model.running {
                        timer.invalidate()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { self.render(view, frame: frame, path: path) }
                    }
                }
                return
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.render(view, frame: frame, path: path) }
            return
        }
        window.setContentSize(frame.size)
        window.center(); window.makeKeyAndOrderFront(nil)
    }
    func render(_ view: NSView, frame: NSRect, path: String) {
            guard model.error == nil else { fputs("Inspection or fixture failed\n", stderr); exit(2) }
            view.frame = frame; view.layoutSubtreeIfNeeded()
            guard let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(frame.width), pixelsHigh: Int(frame.height), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0) else { exit(2) }
            view.cacheDisplay(in: view.bounds, to: bitmap)
            do {
                guard let png = bitmap.representation(using: .png, properties: [:]) else { exit(2) }
                try RenderOutput.write(png, to: URL(fileURLWithPath: path))
                print("Rendered \(path)"); exit(0)
            } catch { fputs("Render failed\n", stderr); exit(2) }
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) { model.cancel() }
}
let app = NSApplication.shared
app.setActivationPolicy(argument("--render") == nil ? .regular : .prohibited)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
