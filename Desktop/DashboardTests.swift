import Foundation

@main struct DashboardTests {
    static func main() throws {
        var count = 0
        func check(_ condition: Bool) {
            precondition(condition)
            count += 1
        }
        check(DiskUsage(free: 10, capacity: 9) == nil)
        check(DiskUsage(free: 0, capacity: 0) == nil)
        check(DiskUsage(free: 0, capacity: nil) == nil)
        check(DiskUsage(free: -1, capacity: 1) == nil)
        check(DiskUsage(free: 10, capacity: 100)?.fraction == 0.9)
        check(DiskUsage(free: 100, capacity: 100)?.fraction == 0)
        let a = ReportGroup(id: "downloads", files: 3, private: 100, decision: .review, reason: .needsCheck)
        let b = ReportGroup(id: "backups", files: 9, private: 200, decision: .protect, reason: .protected)
        let c = ReportGroup(id: "media", files: 1, private: 400, decision: .hold, reason: .unknown)
        let list = ReviewList([a, b, c], pending: ["downloads", "backups", "missing"])
        check(list.groups.map(\.id) == ["media", "backups", "downloads"])
        check(list.rows(.protected).map(\.id) == ["backups"])
        check(list.rows(.check).map(\.id) == ["media", "downloads"])
        check(list.rows(.later).map(\.id) == ["downloads"])
        check(list.chosen("downloads", filter: .protected)?.id == "backups")
        check(list.chosen("backups", filter: .all)?.id == "backups")
        check(ReviewList([], pending: []).chosen("media", filter: .all) == nil)
        let model = Inspector()
        check(model.imported && model.developer)
        check(model.korean == CommandLine.arguments.contains("--korean"))
        check(model.t("한글", "English") == (CommandLine.arguments.contains("--korean") ? "한글" : "English"))
        check(model.report != nil)
        let token = model.generation
        model.developer.toggle()
        model.korean.toggle()
        check(model.generation == token && model.report != nil)
        model.target(URL(fileURLWithPath: "/System/Volumes/Data"))
        check(model.generation != token && model.report == nil && !model.imported)
        check(model.contentInspection == .off && !model.inspectDeveloper)
        print("PASS: \(count) dashboard checks")
    }
}
