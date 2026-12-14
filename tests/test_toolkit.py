import json
import unittest
from urllib.parse import urlsplit

from governed_ai.evaluation import CaseResult, Expectations, evaluate, load_cases, report_passed
from governed_ai.gateway import request_for
from governed_ai.preview import demo_inputs, run_preview
from governed_ai.workflow import call_agent, load_attempts, read_expectations, save_results


class MockCursor:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class ToolkitTests(unittest.TestCase):
    def test_synthetic_reference_excludes_recovery_and_pending(self):
        expected, _ = demo_inputs()
        self.assertEqual(expected, Expectations(1, "Commerce Data"))

    def test_offline_preview_and_regression(self):
        results, passed = run_preview()
        self.assertEqual(len(results), 5)
        self.assertTrue(passed)
        results, passed = run_preview(simulate_regression=True)
        self.assertFalse(passed)
        self.assertEqual([item.case_id for item in results if not item.passed], ["orders_combined"])

    def test_missing_and_duplicate_cases_fail_the_report(self):
        passed = CaseResult("orders_count", True, 3, "")
        self.assertFalse(report_passed([passed], ["orders_count", "orders_runbook"]))
        self.assertFalse(report_passed([passed, passed], ["orders_count"]))

    def test_combined_case_with_wrong_document_fails(self):
        case = next(item for item in load_cases() if item["id"] == "orders_combined")
        response = {"content": [{
            "type": "text", "text": "Failed runs: 1\nCheck the source file in S3.",
            "annotations": [{"type": "cortex_search_citation", "doc_title": "Other docs",
                             "text": "Check the source file in S3."}],
        }]}
        result = evaluate(lambda _: response, Expectations(1, "Commerce Data"), [case])[0]
        self.assertFalse(result.passed)
        self.assertEqual(result.detail, "Failed checks: citation")

    def test_evaluator_persists_failures_without_exposing_exception_content(self):
        def fail(_case):
            raise ValueError("example secret")

        result = evaluate(fail, Expectations(1, "Commerce Data"), load_cases()[:1])[0]
        self.assertFalse(result.passed)
        self.assertNotIn("example secret", result.detail)

    def test_gateway_targets_snowflake_only(self):
        request = request_for("sample_dev", "test-placeholder", "openai-gpt-5")
        self.assertEqual(urlsplit(request.full_url).netloc, "sample-dev.snowflakecomputing.com")
        self.assertEqual(json.loads(request.data)["model"], "openai-gpt-5")
        for host in ("https://example.org", "foo/bar", "foo@other"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                request_for(host, "test-placeholder", "openai-gpt-5")

    def test_reference_query_and_role_scoped_agent_request(self):
        cursor = MockCursor((1,), [("Commerce Data",)])
        self.assertEqual(read_expectations(cursor), Expectations(1, "Commerce Data"))
        self.assertIn("ROW_NUMBER()", cursor.calls[0][0])
        cursor.row = ('{"content":[]}',)
        call_agent(cursor, {"question": "How many failed?"})
        sql, params = cursor.calls[-1]
        self.assertIn("DATA_AGENT_RUN", sql)
        self.assertEqual(json.loads(params[1])["messages"][0]["content"][0]["text"], "How many failed?")

    def test_writes_use_bound_parameters_and_stable_keys(self):
        cursor = MockCursor()
        load_attempts(cursor)
        sql, params = cursor.calls[-1]
        self.assertIn("target.attempt_no = fixture.attempt_no", sql)
        self.assertEqual(len(json.loads(params[0])), 7)
        save_results(cursor, "manual_run", [CaseResult("orders_count", True, 1, "pass")])
        sql, params = cursor.calls[-1]
        self.assertIn("target.case_id = result.case_id", sql)
        self.assertEqual(params, ("manual_run", "orders_count", True, 1, "pass"))


if __name__ == "__main__":
    unittest.main()
