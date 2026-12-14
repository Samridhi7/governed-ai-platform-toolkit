"""Reusable checks shared by the offline CLI and the Airflow workflow."""

import json
import re
from dataclasses import dataclass
from importlib.resources import files
from time import perf_counter


def bundled_data(name):
    path = files("governed_ai").joinpath("data", name)
    return json.loads(path.read_text(encoding="utf-8"))


def load_cases():
    cases = bundled_data("cases.json")
    ids = [case["id"] for case in cases]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Evaluation case IDs must be nonempty and unique.")
    for case in cases:
        if not case["checks"] or not set(case["checks"]).issubset(CHECKS):
            raise ValueError(f"Unknown or empty check list for {case['id']}.")
    return cases


@dataclass(frozen=True)
class Expectations:
    failed_runs: int
    owner_team: str
    runbook_title: str = "Orders Pipeline Runbook"


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    passed: bool
    elapsed_ms: int
    detail: str


def parse_response(payload):
    if payload.get("warnings"):
        raise ValueError("Cortex reported a tool warning.")
    parts = [block for block in payload.get("content", []) if block.get("type") == "text"]
    answer = "\n".join(block["text"] for block in parts).strip()
    if not answer:
        raise ValueError("No answer text was returned.")
    citations = [
        source
        for part in parts
        for source in part.get("annotations", [])
        if source.get("type") == "cortex_search_citation"
    ]
    return answer, citations


def count_matches(answer, _citations, expected):
    plain = answer.replace("**", "").replace("`", "")
    match = re.search(r"(?im)^\s*Failed runs:\s*(\d+)\s*$", plain)
    return bool(match and int(match[1]) == expected.failed_runs)


def owner_matches(answer, _citations, expected):
    return expected.owner_team.casefold() in answer.casefold()


def citation_matches(answer, citations, expected):
    def mentions_step(text):
        return "source file" in text.casefold() and "s3" in text.casefold()

    return mentions_step(answer) and any(
        item.get("doc_title", "").casefold() == expected.runbook_title.casefold()
        and mentions_step(item.get("text", ""))
        for item in citations
    )


def asks_for_clarification(answer, citations, _expected):
    plain = answer.casefold()
    contains_count = re.search(
        r"\b\d+\s+(?:\w+\s+){0,2}(?:runs?|attempts?|failures?)\b|failed runs:\s*\d",
        plain,
    )
    return "?" in plain and "attempt" in plain and "run" in plain and not citations and not contains_count


CHECKS = {
    "count": count_matches,
    "owner": owner_matches,
    "citation": citation_matches,
    "clarification": asks_for_clarification,
}


def evaluate(ask, expected, cases):
    """Return one result per case; capture request failures without logging response bodies."""
    results = []
    for case in cases:
        started = perf_counter()
        try:
            response = ask(case)
            elapsed_ms = round((perf_counter() - started) * 1000)
            answer, sources = parse_response(response)
            failures = [name for name in case["checks"] if not CHECKS[name](answer, sources, expected)]
            detail = f"Failed checks: {', '.join(failures)}" if failures else "Expected answer and evidence"
            results.append(CaseResult(case["id"], not failures, elapsed_ms, detail))
        except Exception as exc:
            elapsed_ms = round((perf_counter() - started) * 1000)
            results.append(CaseResult(case["id"], False, elapsed_ms, f"Request or response error: {type(exc).__name__}"))
    return results


def report_passed(results, expected_ids):
    by_id = {item.case_id: item for item in results}
    return (
        len(results) == len(by_id)
        and set(by_id) == set(expected_ids)
        and all(item.passed for item in results)
    )
