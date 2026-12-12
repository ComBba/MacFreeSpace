import Foundation

@main struct GuidanceTests {
    static func main() {
        let ids = ["other-home", "backups", "system-data", "recovery", "ai-history", "ai-profiles", "orca-app", "workspace-history", "workspaces", "docker", "system-variable", "other-users", "downloads", "ci", "npm", "app-cache", "other-cache", "evidence", "models", "apps", "apple-dev", "git-projects", "android", "ai-tools", "local-tools", "documents", "media", "desktop", "library", "orca", "trash", "app-support", "temporary", "shared-library", "other-volume"]
        func group(_ id: String, _ decision: Decision = .hold, _ reason: Reason = .unknown) -> ReportGroup {
            ReportGroup(id: id, files: 5, private: 1000, decision: decision, reason: reason)
        }
        var checks = 0
        for id in ids {
            let ko = Guidance(group(id), korean: true)
            let en = Guidance(group(id), korean: false)
            precondition(!ko.purpose.isEmpty && !ko.impact.isEmpty && !ko.next.isEmpty)
            precondition(!en.purpose.isEmpty && !en.impact.isEmpty && !en.next.isEmpty)
            precondition(ko.purpose != en.purpose && ko.symbol == en.symbol)
            precondition(ko.purpose.count <= 70 && ko.impact.count <= 70 && ko.next.count <= 70)
            precondition(!ko.next.contains("삭제하세요") && !en.next.contains("Delete"))
            checks += 5
        }
        let backup = Guidance(group("backups", .protect, .protected), korean: true)
        precondition(backup.next.hasPrefix("보호 중"))
        precondition(backup.impact.contains("돌아갈 수 없습니다"))
        let docker = Guidance(group("docker", .protect, .protected), korean: false)
        precondition(docker.impact.contains("service data") && docker.next.contains("data volumes"))
        let partial = Guidance(group("downloads", .review, .partial), korean: true)
        precondition(partial.next.contains("누락") && !partial.next.contains("비교"))
        let unknown = Guidance(group("new-category"), korean: true)
        precondition(unknown.impact.contains("판단할 수 없습니다"))
        let temporary = Guidance(group("temporary", .review, .needsCheck), korean: true)
        precondition(temporary.purpose.contains("미확인"))
        checks += 6
        print("PASS: \(checks) guidance checks across \(ids.count) categories")
    }
}
