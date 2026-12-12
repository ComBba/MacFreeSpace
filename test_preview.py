import unittest
from dataclasses import replace

from preview import Candidate, fingerprint, project, rehearse


def candidates() -> list[Candidate]:
    common: dict[str, object] = {
        "shared": False, "evidenceComplete": True, "privateSizeSupported": True,
        "inUse": False, "activeReference": False, "indirectReference": False,
        "rollbackReference": False, "linkCount": 1,
    }
    return [
        Candidate(1, 3, 900, 400, "cache", {**common, "rebuildVerified": True,
                                          "frequentReuse": False, "jobCanStart": False}),
        Candidate(1, 4, 900, 2500, "archive", {
            **common, "restoreVerified": True, "restorable": True, "cold": True,
            "archiveAllocated": 300, "overhead": 200, "available": 5000, "peakRequired": 4000,
            "metadataRestored": True, "hashMatches": True, "originalFormatRequired": False,
            "archiveCostAlreadyPaid": False, "originalRetained": False,
        })]


class PreviewTests(unittest.TestCase):
    def test_totals_derive_from_verified_distinct_files(self) -> None:
        items = candidates()
        self.assertEqual(project(5000, items), {"projectedFree": 7400, "selectedFree": 5000,
                                                "eligibleCount": 2, "selectedCount": 0})
        self.assertEqual(project(5000, items, ("1:4",))["selectedFree"], 7000)
        self.assertEqual(project(5000, items, ("1:3",))["selectedFree"], 5400)

    def test_all_critical_fields_required(self) -> None:
        for item in candidates():
            for key in item.facts:
                with self.subTest(field=key):
                    less = {k: v for k, v in item.facts.items() if k != key}
                    self.assertEqual(project(5000, [replace(item, facts=less)])["eligibleCount"], 0)

    def test_recheck_invalidates_projection(self) -> None:
        for item in candidates():
            for changes in ({"activeReference": True}, {"protected": True}, {"linkCount": 2},
                            {"inUse": True}, {"evidenceComplete": False}, {"shared": True}):
                blocked = replace(item, facts={**item.facts, **changes})
                self.assertEqual(project(5000, [blocked])["projectedFree"], 5000)
                with self.assertRaises(ValueError):
                    project(5000, [blocked], (item.identity,))
        self.assertEqual(project(4999, candidates())["projectedFree"], 5399)

    def test_overlap_device_and_selection_rejected(self) -> None:
        a, b = candidates()
        for other in (a, replace(b, inode=a.inode), replace(b, device=2)):
            with self.assertRaises(ValueError):
                project(5000, [a, other])
        for selection in (("1:3", "1:3"), ("missing",)):
            with self.assertRaises(ValueError):
                project(5000, [a, b], selection)

    def test_dry_run_only_expiry_replay_and_change(self) -> None:
        used: set[str] = set()
        items = candidates()
        chosen = ("1:3",)
        digest = fingerprint("scope", 5000, items, chosen, 100)
        for now, scope, selection, current in (
            (100, "scope", chosen, items), (99, "other", chosen, items),
            (99, "scope", ("1:4",), items),
            (99, "scope", chosen, [replace(items[0], modified_ns=901), items[1]]),
        ):
            with self.assertRaises(ValueError):
                rehearse(digest, scope, 5000, current, selection, 100, now, used)
        self.assertFalse(used)
        result = rehearse(digest, "scope", 5000, items, chosen, 100, 99, used)
        self.assertEqual(result, {"changed": 0, "simulation": True, "planned": 1})
        with self.assertRaises(ValueError):
            rehearse(digest, "scope", 5000, items, chosen, 100, 99, used)
