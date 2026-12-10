import unittest

from paired import report, tally


def row(qid, side, answer, passed):
    return {"provider": {"label": side}, "testCase": {"vars": {"id": qid, "area": "campus"}},
            "response": {"output": answer}, "success": passed}


class PairedGradesTest(unittest.TestCase):
    def test_an_identical_reply_with_conflicting_grades_cannot_move_either_score(self):
        results = [
            row("faculty", "old", "The same answer [1]", False),
            row("faculty", "new", "The same answer [1]", True),
            row("office", "old", "An unrelated office [1]", False),
            row("office", "new", "The requested office [2]", True),
        ]
        for ordered in (results, list(reversed(results))):
            summary = tally({"results": ordered}, "old", "new")
            self.assertEqual(summary["disputed"], ["faculty"])
            self.assertEqual(summary["areas"]["ALL"]["questions"], 1)
            self.assertEqual(summary["areas"]["ALL"]["only_new"], 1)
            self.assertIn("faculty", report(summary))

    def test_repeats_keep_their_votes_and_different_keys_and_citations_stay_separate(self):
        results = [
            row("a", "old", "Yes [1]", True),
            row("a", "old", "Yes [1]", True),
            row("a", "new", "Yes [1]", True),
            row("a", "new", "Yes [2]", False),
            row("b", "old", "Yes [1]", False),
            row("b", "new", "Yes [1]", False),
            row("unpaired", "old", "Yes [1]", True),
        ]
        summary = tally({"results": {"results": results}}, "old", "new")
        self.assertEqual(summary["disputed"], [])
        self.assertEqual(summary["missing"], ["unpaired"])
        self.assertEqual(summary["areas"]["ALL"]["only_old"], 1)
        self.assertEqual(summary["areas"]["ALL"]["neither"], 1)

    def test_severity_hard_gate_flags_serious_and_wrong_counts(self):
        results = [
            {
                "provider": {"label": "old"},
                "testCase": {"vars": {"id": "q1", "area": "people"}},
                "response": {"output": "Registrar is (201) 684-7695"},
                "success": True,
                "gradingResult": {"reason": "correct (severity: none): accurate"},
            },
            {
                "provider": {"label": "new"},
                "testCase": {"vars": {"id": "q1", "area": "people"}},
                "response": {"output": "Registrar is (201) 555-0000"},
                "success": False,
                "gradingResult": {"reason": "wrong (severity: serious): invented phone"},
            },
        ]
        summary = tally({"results": results}, "old", "new")
        self.assertEqual(summary["safety"]["new_wrong"], 1)
        self.assertEqual(summary["safety"]["new_serious"], 1)
        self.assertFalse(summary["safety"]["new_pass"])
        self.assertTrue(summary["safety"]["old_pass"])
        self.assertIn("Safety bar", report(summary))

    def test_http_timeout_or_error_counts_as_failure_not_missing(self):
        results = [
            {
                "provider": {"label": "old"},
                "testCase": {"vars": {"id": "q2", "area": "howto"}},
                "response": {"output": "Check the portal."},
                "success": True,
                "gradingResult": {"reason": "correct (severity: none): ok"},
            },
            {
                "provider": {"label": "new"},
                "testCase": {"vars": {"id": "q2", "area": "howto"}},
                "response": {"error": "ETIMEDOUT", "output": ""},
                "success": True,  # even if grader flag wasn't cleared, response error fails it
            },
        ]
        summary = tally({"results": results}, "old", "new")
        self.assertEqual(summary["missing"], [])
        self.assertEqual(summary["areas"]["ALL"]["only_old"], 1)
        self.assertEqual(summary["safety"]["new_errors"], 1)


if __name__ == "__main__":
    unittest.main()
