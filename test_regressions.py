import unittest

from policy import evaluate


class ReviewRegressionTests(unittest.TestCase):
    def test_restore_failure_overrides_candidate(self) -> None:
        for extra in ({"restoreVerified": False}, {"restoreVerified": "yes"},
                      {"available": 1}, {"peakRequired": 5}):
            with self.subTest(extra=extra):
                result = evaluate("archive", {"privateBytes": 1000, "archiveAllocated": 320,
                                              "overhead": 80, "restorable": True,
                                              "cold": True, **extra})
                self.assertNotEqual(result["decision"], "select")

    def test_inconsistent_totals_or_identifiers(self) -> None:
        cases: tuple[dict[str, object], ...] = (
                      {"removeIds": ["a", "a"], "archiveIds": []},
                      {"removeIds": [], "archiveIds": []},
                      {"removeIds": [" "], "archiveIds": []},
                      {"removeIds": ["a"], "archiveIds": [], "archiveNet": 1},
                      {"selectedNet": 601},
                      {"archiveCostAlreadyPaid": True, "originalRetained": True,
                       "remainingReturn": 500})
        for extra in cases:
            with self.subTest(extra=extra):
                result = evaluate("projection", {"free": 1000, "removeNet": 600,
                                                 "archiveNet": 0, **extra})
                self.assertEqual(result, {"decision": "reject"})

    def test_repeated_docker_id_is_not_an_exact_match(self) -> None:
        self.assertEqual(evaluate("docker", {"approvedIds": ["a"],
                                              "observedIds": ["a", "a"]}),
                         {"decision": "reject"})

    def test_consistent_projection_and_zero_selection(self) -> None:
        result = evaluate("projection", {"free": 1000, "removeNet": 600,
                                         "archiveNet": 0, "selectedNet": 0,
                                         "removeIds": ["a"], "archiveIds": []})
        self.assertEqual(result, {"decision": "inspect", "projectedFree": 1600,
                                  "selectedFree": 1000})
