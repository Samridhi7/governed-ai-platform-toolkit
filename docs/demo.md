# Engineering walkthrough

## Five-minute demo

1. Open the companion assistant and ask how many Orders runs ultimately failed and what to check first.
2. Open the fixture and point out the successful retry on run 101 and the unfinished run 104. The expected count is one. The cited runbook tells the engineer to check S3 for the source file.
3. Run `python -m governed_ai.preview` to show passing local checks. Then run `python -m governed_ai.preview --simulate-regression` to show how a wrong count fails the combined case even when its citation is correct.
4. If configured, trigger the Airflow DAG. Show ingestion, evaluation, and report, then locate the stored results by Airflow run ID.
5. If configured, send the gateway demo request. Show a trace and the separate metered usage query. Mention that usage data can appear after the trace.

## Evaluation findings you can reproduce offline

| Scenario | Expected outcome |
| --- | --- |
| Correct count and supporting runbook | Combined check passes. |
| Incorrect count and supporting runbook | Combined check fails on the number. |
| Correct count with unrelated evidence | Combined check fails on the citation. |
| Missing case in the report | Report is incomplete and fails. |

## Operational tradeoffs

- Text assertions make a small test suite quick to debug. Output phrasing can change while the answer stays correct. Add structured outputs or check the tool results directly for stricter rollouts.
- A five-case suite is fast and economical. Grow it with real questions once you understand who will use the assistant and which mistakes matter most.
- A single-call gateway trace helps investigate request timing. Account Usage gives metered spend across calls, with different reporting timing.
- Use a synthetic environment to demo the full workflow. Evaluate permissions, costs, and operating limits in the target environment before staging customer or employee data.
