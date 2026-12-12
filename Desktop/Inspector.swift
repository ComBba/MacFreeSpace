import AppKit
import SwiftUI
import UniformTypeIdentifiers

let python = "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3"
let arguments = CommandLine.arguments
func argument(_ flag: String) -> String? {
    guard let index = arguments.firstIndex(of: flag), index + 1 < arguments.count else { return nil }
    return arguments[index + 1]
}

final class Inspector: ObservableObject {
    @Published var korean = arguments.contains("--korean") && !arguments.contains("--english")
    @Published var developer = false
    @Published var contentInspection = ContentInspection.off {
        didSet { if oldValue != contentInspection && !fixture && !imported { report = nil; generation = UUID() } }
    }
    @Published var inspectDeveloper = false {
        didSet { if oldValue != inspectDeveloper && !fixture && !imported { report = nil; generation = UUID() } }
    }
    @Published var folder: URL?
    @Published var report: Report?
    @Published var error: String?
    @Published var running = false
    @Published var finished: Date?
    private var process: Process?
    private var request = UUID()
    private var invalidOptions = false
    let projectRoot: URL?
    @Published var fixture = false
    @Published var imported = false
    @Published var generation = UUID()

    init() {
        projectRoot = (argument("--project-root").map { URL(fileURLWithPath: $0) } ?? Bundle.main.resourceURL)?.standardizedFileURL.resolvingSymlinksInPath()
        fixture = argument("--fixture") != nil
        if let path = argument("--fixture") ?? argument("--snapshot") {
            imported = !fixture
            do { report = try Report.read(Data(contentsOf: URL(fileURLWithPath: path))); finished = Date() }
            catch { self.error = t("이 보고서를 열 수 없습니다.", "Unable to open this report.") }
        }
        if arguments.contains("--developer") { developer = true }
        inspectDeveloper = arguments.contains("--developer")
        do { contentInspection = try ContentInspection.parse(duplicates: arguments.contains("--duplicates"), archive: argument("--archive")) }
        catch { self.error = t("내용 검사 옵션이 잘못되었습니다.", "Invalid inspection options."); invalidOptions = true }
    }
    func t(_ ko: String, _ en: String) -> String { korean ? ko : en }
    func showExample() {
        guard let url = Bundle.main.url(forResource: "example", withExtension: "json"),
              let data = try? Data(contentsOf: url), let sample = try? Report.read(data) else {
            error = t("예시 보고서를 열 수 없습니다.", "Sample unavailable.")
            return
        }
        folder = nil; imported = false; fixture = true; error = nil; finished = nil
        report = sample; generation = UUID()
    }
    func loadSnapshot() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.json]
        guard panel.runModal() == .OK, let path = panel.url else { return }
        do {
            let info = try path.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
            guard info.isRegularFile == true, info.isSymbolicLink == false, let size = info.fileSize, size <= 2_000_000 else {
                throw CocoaError(.fileReadTooLarge)
            }
            let saved = try Report.read(Data(contentsOf: path))
            folder = nil; imported = true; fixture = false
            finished = nil; report = saved; error = nil; generation = UUID()
        } catch {
            self.error = t("이 보고서를 열 수 없습니다. 검사 결과 JSON을 선택하세요.", "Choose a valid inspection report in JSON format.")
        }
    }
    func target(_ url: URL) {
        fixture = false; imported = false; folder = url
        report = nil; finished = nil; error = nil; generation = UUID()
        contentInspection = .off; inspectDeveloper = false
    }
    func choose() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.allowsMultipleSelection = false
        if panel.runModal() == .OK { if let url = panel.url { target(url) } }
    }
    func cancel() {
        guard running else { return }
        request = UUID()
        process?.terminate()
        process = nil
        running = false
        report = nil
        error = t("검사를 취소했습니다. 결과를 확정하지 않았습니다.", "Inspection cancelled. Results were not finalized.")
    }
    func scan() {
        guard !running, !invalidOptions, let folder else { return }
        guard let root = projectRoot else {
            error = t("실행 시 --project-root 인자가 필요합니다.", "Launch with --project-root."); return
        }
        let script = root.appendingPathComponent("report.py")
        guard FileManager.default.isExecutableFile(atPath: python),
              FileManager.default.fileExists(atPath: script.path),
              script.resolvingSymlinksInPath().deletingLastPathComponent() == root else {
            error = t("신뢰한 프로젝트의 report.py 또는 Python 3.14를 찾을 수 없습니다.", "Trusted report.py or Python 3.14 is unavailable."); return
        }
        report = nil; error = nil; finished = nil; generation = UUID()
        let token = UUID(); request = token
        let task = Process(); let output = Pipe()
        task.executableURL = URL(fileURLWithPath: python)
        task.arguments = ["-B", script.path, folder.path]
        task.arguments?.append(contentsOf: contentInspection.arguments)
        if folder.path == "/System/Volumes/Data" {
            task.arguments?.append("--skip-private")
        } else if inspectDeveloper {
            task.arguments?.append("--developer")
        }
        task.currentDirectoryURL = root
        task.environment = ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "LANG": "en_US.UTF-8"]
        task.standardOutput = output; task.standardError = output
        do { try task.run() } catch { self.error = error.localizedDescription; return }
        process = task; running = true
        DispatchQueue.global(qos: .userInitiated).async {
            let data = output.fileHandleForReading.readDataToEndOfFile()
            task.waitUntilExit()
            DispatchQueue.main.async {
                guard self.request == token else { return }
                self.running = false; self.process = nil
                guard task.terminationStatus == 0 else {
                    self.error = self.t("검사 엔진 오류. 결과는 사용할 수 없습니다.", "Inspection engine failed. Results are unavailable."); return
                }
                do { self.report = try Report.read(data); self.finished = Date() }
                catch { self.error = self.t("보고서 형식이 잘못되었습니다.", "Invalid report format.") }
            }
        }
    }
}
