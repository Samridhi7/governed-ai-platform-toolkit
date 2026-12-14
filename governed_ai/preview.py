"""Run the evaluator against deterministic sample responses, without Airflow or Snowflake."""

import argparse
import json
from dataclasses import asdict

from governed_ai.evaluation import Expectations, bundled_data, evaluate, load_cases, report_passed


def demo_inputs():
    fixture = bundled_data("demo.json")
    latest = {}
    for row in fixture["attempts"]:
        if row[1] == "ORD" and (row[0] not in latest or row[2] > latest[row[0]][2]):
            latest[row[0]] = row
    failed = sum(row[3] == "FAILED" and row[4] for row in latest.values())
    owner = next(row[2] for row in fixture["pipelines"] if row[0] == "ORD")
    doc = next(row for row in fixture["runbooks"] if row[0] == "orders")
    return Expectations(failed, owner, doc[2]), doc


def run_preview(simulate_regression=False):
    expected, doc = demo_inputs()
    cases = load_cases()

    def simulated_answer(case):
        pieces, sources = [], []
        if "count" in case["checks"]:
            number = 2 if simulate_regression and case["id"] == "orders_combined" else expected.failed_runs
            pieces.append(f"Failed runs: {number}")
        if "owner" in case["checks"]:
            pieces.append(f"Owner: {expected.owner_team}")
        if "citation" in case["checks"]:
            pieces.append("Check whether the source file arrived in S3.")
            sources.append({
                "type": "cortex_search_citation", "doc_title": doc[2], "text": doc[3],
            })
        if "clarification" in case["checks"]:
            pieces.append("Which pipeline, and do you mean failed attempts or completed runs?")
        return {"content": [{"type": "text", "text": "\n".join(pieces), "annotations": sources}]}

    results = evaluate(simulated_answer, expected, cases)
    return results, report_passed(results, [case["id"] for case in cases])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate-regression", action="store_true")
    args = parser.parse_args()
    results, passed = run_preview(args.simulate_regression)
    print(json.dumps({"mode": "offline", "passed": passed, "cases": [asdict(item) for item in results]}, indent=2))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
