import Foundation

@main struct ContractTests {
    static func main() throws {
        let path = CommandLine.arguments[1]
        let data = try Data(contentsOf: URL(fileURLWithPath: path))
        let baseline = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        var count = 0
        func check(_ value: [String: Any], valid: Bool) throws {
            let encoded = try JSONSerialization.data(withJSONObject: value)
            let accepted = (try? Report.read(encoded)) != nil
            guard accepted == valid else { fatalError("Unexpected contract acceptance") }
            count += 1
        }
        try check(baseline, valid: true)
        for key in ["files", "private", "projectedFree"] {
            var wrong = baseline
            wrong[key] = (baseline[key] as! Int64) + 1
            try check(wrong, valid: false)
        }
        var extra = baseline; extra["future"] = "ignored"; try check(extra, valid: true)
        for key in baseline.keys where !["archive", "duplicates", "developer"].contains(key) {
            var missing = baseline; missing.removeValue(forKey: key); try check(missing, valid: false)
        }
        for key in ["free", "projectedFree", "conditionalBytes", "files", "private", "allocated", "logical", "skipped"] {
            var negative = baseline; negative[key] = -1; try check(negative, valid: false)
        }
        var schema = baseline; schema["schema"] = 2; try check(schema, valid: false)
        var groups = baseline["groups"] as! [[String: Any]]
        var duplicate = baseline; duplicate["groups"] = [groups[0], groups[0]]; try check(duplicate, valid: false)
        groups[0]["decision"] = "delete"; var unknown = baseline; unknown["groups"] = groups; try check(unknown, valid: false)
        groups = baseline["groups"] as! [[String: Any]]
        groups[0]["reason"] = "unsafe"; unknown["groups"] = groups; try check(unknown, valid: false)
        var overflow = baseline; overflow["conditionalBytes"] = Int64.max; try check(overflow, valid: false)
        var duplicateDetail = baseline
        duplicateDetail.removeValue(forKey: "archive")
        duplicateDetail["duplicates"] = ["extraCopies": 1, "extraLogical": 123, "reclaimable": 0, "selected": 0]
        try check(duplicateDetail, valid: true)
        duplicateDetail["duplicates"] = ["extraCopies": 1, "extraLogical": 123, "reclaimable": 123, "selected": 0]
        try check(duplicateDetail, valid: false)
        for key in ["capacity", "exclusions"] {
            var bad = baseline
            if key == "capacity" { bad[key] = 1 } else { bad[key] = ["errno": Int64.max] }
            try check(bad, valid: false)
        }
        for copies in [0, 1, 2, 3, Int64.max] {
            duplicateDetail["duplicates"] = ["extraCopies": 1, "extraLogical": 123, "reclaimable": 0, "selected": 0,
                "matches": [["copies": copies, "size": 123]]] as [String: Any]
            try check(duplicateDetail, valid: copies == 2)
        }
        var developerDetail = baseline
        developerDetail["developer"] = ["git": [["decision": "hold"]], "directories_observed": 4, "failures": 0, "excluded": 1, "complete": false] as [String: Any]
        try check(developerDetail, valid: true)
        developerDetail["developer"] = ["git": [], "directories_observed": -1, "failures": 0, "excluded": 1, "complete": false] as [String: Any]
        try check(developerDetail, valid: false)
        var archiveDetail = baseline
        archiveDetail["archive"] = ["measurements": ["files": 3], "estimatedAllocation": 4096, "reserve": 1048576, "eligibleToReplace": false] as [String: Any]
        try check(archiveDetail, valid: true)
        archiveDetail["archive"] = ["measurements": ["files": 3], "estimatedAllocation": 4096, "reserve": 1048576, "eligibleToReplace": true] as [String: Any]
        try check(archiveDetail, valid: false)
        for mode in ContentInspection.allCases {
            let flags = mode.arguments
            let parsed = try ContentInspection.parse(duplicates: flags.contains("--duplicates"), archive: flags.contains("--archive") ? flags.last : nil)
            precondition(parsed == mode); count += 1
        }
        for value in ["logs", "documents", "invalid"] {
            do { _ = try ContentInspection.parse(duplicates: true, archive: value); fatalError("Conflicting inspection options accepted") }
            catch { count += 1 }
        }
        do { _ = try ContentInspection.parse(duplicates: false, archive: "invalid"); fatalError("Invalid archive mode accepted") }
        catch { count += 1 }
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("disk-space-render-test-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: directory) }
        let output = directory.appendingPathComponent("existing.png")
        let original = Data("original".utf8)
        try RenderOutput.write(original, to: output)
        do { try RenderOutput.write(Data("replacement".utf8), to: output); fatalError("Render overwrote existing data") }
        catch { let saved = try Data(contentsOf: output); precondition(saved == original); count += 1 }
        let link = directory.appendingPathComponent("link.png")
        try FileManager.default.createSymbolicLink(at: link, withDestinationURL: output)
        do { try RenderOutput.write(Data("replacement".utf8), to: link); fatalError("Render followed symlink") }
        catch { let saved = try Data(contentsOf: output); precondition(saved == original); count += 1 }
        print("PASS: \(count) JSON contract checks")
    }
}
