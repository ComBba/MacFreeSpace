import copy
import json
import unittest
from collections.abc import Callable
from pathlib import Path

from policy import evaluate


class AcceptanceTests(unittest.TestCase):
    pass


def _acceptance_test(
    area: str, given: dict[str, object], expected: dict[str, object],
) -> Callable[[unittest.TestCase], None]:
    def test(self: unittest.TestCase) -> None:
        self.assertEqual(evaluate(area, copy.deepcopy(given)), expected)
    return test


_document = json.loads(Path(__file__).with_name("acceptance.json").read_text())
for _case in _document["cases"]:
    setattr(AcceptanceTests, f"test_{_case['id']}", _acceptance_test(
        _case["area"], _case["input"], _case["expected"],
    ))


class SafetyTests(unittest.TestCase):
    def test_empty_facts_never_select(self) -> None:
        for area in ("cache", "dependency", "ci", "worktree", "orca", "backup",
                     "release", "docker", "download", "file", "apply", "restore",
                     "result", "projection", "archive", "new-category"):
            with self.subTest(area=area):
                self.assertNotEqual(evaluate(area, {})["decision"], "select")

    def test_cache_each_required_fact_is_necessary(self) -> None:
        complete: dict[str, object] = {
            "rebuildVerified": True, "inUse": False, "indirectReference": False,
        }
        for key in complete:
            partial = complete.copy()
            del partial[key]
            with self.subTest(key=key):
                self.assertEqual(evaluate("cache", partial), {"decision": "inspect"})

    def test_false_strings_and_numbers_are_not_boolean_evidence(self) -> None:
        values: tuple[object, ...] = ("true", "false", 0, 1, None, [])
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(evaluate("cache", {
                    "rebuildVerified": value, "inUse": False, "indirectReference": False,
                }), {"decision": "inspect"})

    def test_protection_wins_over_rebuild(self) -> None:
        for key in ("inUse", "launcherReference", "activeReference", "rollbackReference",
                    "permissionDenied", "locked", "protected", "jobCanStart"):
            with self.subTest(key=key):
                facts: dict[str, object] = {
                    "rebuildVerified": True, "inUse": False, "indirectReference": False,
                }
                facts[key] = True
                self.assertEqual(evaluate("cache", facts), {"decision": "protect"})

    def test_conflicting_or_incomplete_evidence_blocks_selection(self) -> None:
        for extra in ({"conflictingEvidence": True}, {"evidenceComplete": False}):
            with self.subTest(extra=extra):
                self.assertEqual(evaluate("cache", {
                    "rebuildVerified": True, "inUse": False,
                    "indirectReference": False, **extra,
                }), {"decision": "inspect"})

    def test_malformed_safety_evidence_blocks_otherwise_valid_candidate(self) -> None:
        for extra in ({"activeReference": "true"}, {"inUse": 0},
                      {"evidenceComplete": None}, {"keepCount": True}):
            with self.subTest(extra=extra):
                self.assertEqual(evaluate("cache", {
                    "rebuildVerified": True, "inUse": False,
                    "indirectReference": False, **extra,
                }), {"decision": "inspect"})

    def test_malformed_archive_space_evidence_blocks_selection(self) -> None:
        self.assertEqual(evaluate("archive", {
            "privateBytes": 1000, "archiveAllocated": 100, "overhead": 0,
            "cold": True, "restorable": True, "available": -1, "peakRequired": 50,
        }), {"decision": "inspect"})

    def test_download_missing_keeper_evidence(self) -> None:
        complete: dict[str, object] = {
            "local": True, "equalContent": True, "metadataEqual": True,
            "independent": True, "keepCount": 1,
        }
        for key in complete:
            facts = complete.copy()
            del facts[key]
            with self.subTest(key=key):
                self.assertEqual(evaluate("download", facts), {"decision": "inspect"})

    def test_download_special_files_are_not_selectable(self) -> None:
        for key in ("symlink", "alias", "package", "syncPath", "partialDownload",
                    "mountedImage", "meaningfulMetadataDifference"):
            with self.subTest(key=key):
                self.assertEqual(evaluate("download", {
                    "local": True, "equalContent": True, "metadataEqual": True,
                    "independent": True, "keepCount": 1, key: True,
                }), {"decision": "inspect"})

    def test_archive_gain_requires_cold_and_restore_evidence(self) -> None:
        for extra in ({}, {"cold": True}, {"restorable": True}, {"cold": False,
                                                               "restorable": True}):
            with self.subTest(extra=extra):
                self.assertEqual(evaluate("archive", {
                    "privateBytes": 1000, "archiveAllocated": 100, "overhead": 0, **extra,
                }), {"decision": "inspect", "archiveNet": 900})

    def test_archive_exact_space_boundary(self) -> None:
        base: dict[str, object] = {
            "available": 501, "peakRequired": 501, "privateBytes": 1000,
            "archiveAllocated": 100, "overhead": 0, "cold": True, "restorable": True,
        }
        self.assertEqual(evaluate("archive", base), {"decision": "select", "archiveNet": 900})
        base["available"] = 500
        self.assertEqual(evaluate("archive", base), {"decision": "reject", "keepOriginal": True})

    def test_archive_paths_reject_absolute_and_parent_escape(self) -> None:
        for path in ("/outside", "../outside", "safe/../../outside", ""):
            with self.subTest(path=path):
                self.assertEqual(evaluate("archive", {"entry": path}), {
                    "decision": "reject", "keepOriginal": True,
                })

    def test_archive_protection_precedes_validation_failure(self) -> None:
        self.assertEqual(evaluate("archive", {
            "activeReference": True, "hashMatches": False,
        }), {"decision": "protect"})

    def test_invalid_numeric_evidence_is_not_used(self) -> None:
        for value in (True, False, -1, 1.2, "100", None):
            with self.subTest(value=value):
                self.assertEqual(evaluate("projection", {
                    "free": value, "removeNet": 300, "archiveNet": 200,
                }), {"decision": "inspect"})
                self.assertEqual(evaluate("result", {
                    "freeBefore": 100, "freeAfter": value,
                }), {"decision": "inspect"})

    def test_zero_bytes_are_valid_receipt(self) -> None:
        self.assertEqual(evaluate("result", {"freeBefore": 0, "freeAfter": 0}), {
            "decision": "receipt", "netBytes": 0,
        })

    def test_unknown_projection_is_not_zero_filled(self) -> None:
        self.assertEqual(evaluate("projection", {"free": 1000, "removeNet": 100}), {
            "decision": "inspect",
        })

    def test_original_retained_cost_can_make_projection_negative(self) -> None:
        self.assertEqual(evaluate("projection", {
            "free": 1, "originalRetained": True, "archiveAllocated": 2, "overhead": 1,
        }), {"decision": "inspect", "selectedFree": -2})

    def test_docker_malformed_or_incomplete_ids_reject(self) -> None:
        for value in (None, "a", [1], {"a": True}):
            with self.subTest(value=value):
                self.assertEqual(evaluate("docker", {
                    "approvedIds": ["a"], "observedIds": value,
                }), {"decision": "reject"})

    def test_apply_and_restore_never_grant_execution(self) -> None:
        for area in ("apply", "restore"):
            with self.subTest(area=area):
                self.assertEqual(evaluate(area, {"allVerified": True}), {"decision": "inspect"})

    def test_inputs_are_unchanged_and_case_id_is_ignored(self) -> None:
        facts: dict[str, object] = {"id": "S01", "expected": {"decision": "select"}}
        original = copy.deepcopy(facts)
        self.assertEqual(evaluate("cache", facts), {"decision": "inspect"})
        self.assertEqual(facts, original)

    def test_non_string_orca_state_is_held(self) -> None:
        self.assertEqual(evaluate("worktree", {"orcaSession": ["waiting"]}), {
            "decision": "inspect",
        })


if __name__ == "__main__":
    unittest.main()
