# Toolkit runbook

## Airflow evaluation failure

1. Open the failed run in Airflow. Check whether ingestion, evaluation, or reporting failed.
2. For a reporting failure, query `AI_EVAL_RESULTS` by `AIRFLOW_RUN_ID`. Confirm that all case IDs exist and check `DETAIL`. The report intentionally fails when a case is missing or disagrees with its reference.
3. A count mismatch calls for inspecting the generated SQL and the source. Confirm the latest attempt was selected and the run was marked final. For the synthetic Orders fixture, run 101 recovered and run 104 is still pending, so only run 102 is a terminal failure.
4. For a citation mismatch, check whether the correct runbook is indexed and whether the returned excerpt supports the advice. For a clarification mismatch, review the agent's instructions and the expected response in the case file.
5. Fix the underlying issue, run the local tests, then clear the affected task and its downstream report or trigger another run. The fixture and result writes use stable keys, so a retry replaces the case result for the same Airflow run ID.

## Gateway request failure

- **401 or 403.** Check that the token is current and scoped to the intended caller. Compare the caller's gateway grant, account model policy, and approved model access.
- **429 or a budget denial.** Check the model quota and request rate. Review the account guidance before sending more requests.
- **Slow or failed request.** Check the gateway trace in Snowsight or via `AGENT_TRACE_TABLE`, and look for the model, latency, and error. Keep tokens out of ticket attachments.
- **Missing cost row.** Check the monitoring role and allow for Account Usage metering latency. Gateway requests and stored Cortex Agent calls have separate reporting views.
