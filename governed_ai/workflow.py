"""Snowflake operations for idempotent fixture refresh and scheduled evaluations."""

import json

from governed_ai.evaluation import CaseResult, Expectations, bundled_data

SCHEMA = "PIPELINE_AGENT_DEMO.DEMO"
AGENT = f"{SCHEMA}.PIPELINE_ASSISTANT"

INGEST_SQL = f"""
MERGE INTO {SCHEMA}.PIPELINE_ATTEMPTS target
USING (
    SELECT
        value[0]::NUMBER AS run_id, value[1]::VARCHAR AS pipeline_id,
        value[2]::NUMBER AS attempt_no, value[3]::VARCHAR AS status,
        value[4]::BOOLEAN AS is_final, value[5]::VARCHAR::TIMESTAMP_NTZ AS finished_at,
        value[6]::NUMBER AS duration_seconds
    FROM TABLE(FLATTEN(INPUT => PARSE_JSON(%s)))
) fixture
ON target.run_id = fixture.run_id AND target.attempt_no = fixture.attempt_no
WHEN NOT MATCHED THEN INSERT (
    run_id, pipeline_id, attempt_no, status, is_final, finished_at, duration_seconds
) VALUES (
    fixture.run_id, fixture.pipeline_id, fixture.attempt_no, fixture.status,
    fixture.is_final, fixture.finished_at, fixture.duration_seconds
)
"""

REFERENCE_COUNT_SQL = f"""
WITH latest AS (
    SELECT pipeline_id, status, is_final,
           ROW_NUMBER() OVER (PARTITION BY run_id ORDER BY attempt_no DESC) AS position
    FROM {SCHEMA}.PIPELINE_ATTEMPTS
)
SELECT COUNT(*)
FROM latest JOIN {SCHEMA}.PIPELINES USING (pipeline_id)
WHERE latest.position = 1 AND latest.is_final
  AND latest.status = 'FAILED' AND pipelines.pipeline_name = 'Orders'
"""

REFERENCE_OWNER_SQL = f"SELECT owner_team FROM {SCHEMA}.PIPELINES WHERE pipeline_name = 'Orders'"

SAVE_SQL = f"""
MERGE INTO {SCHEMA}.AI_EVAL_RESULTS target
USING (
    SELECT %s::VARCHAR AS airflow_run_id, %s::VARCHAR AS case_id,
           %s::BOOLEAN AS passed, %s::NUMBER AS elapsed_ms, %s::VARCHAR AS detail
) result
ON target.airflow_run_id = result.airflow_run_id AND target.case_id = result.case_id
WHEN MATCHED THEN UPDATE SET
    passed = result.passed, elapsed_ms = result.elapsed_ms, detail = result.detail,
    evaluated_at = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN INSERT (airflow_run_id, case_id, passed, elapsed_ms, detail)
VALUES (result.airflow_run_id, result.case_id, result.passed, result.elapsed_ms, result.detail)
"""

READ_SQL = f"""
SELECT case_id, passed, elapsed_ms, detail
FROM {SCHEMA}.AI_EVAL_RESULTS
WHERE airflow_run_id = %s
ORDER BY case_id
"""


def load_attempts(cursor):
    cursor.execute(INGEST_SQL, (json.dumps(bundled_data("demo.json")["attempts"]),))


def read_expectations(cursor):
    cursor.execute(REFERENCE_COUNT_SQL)
    count = cursor.fetchone()[0]
    cursor.execute(REFERENCE_OWNER_SQL)
    owners = cursor.fetchall()
    if len(owners) != 1:
        raise ValueError("Expected exactly one Orders row in the pipeline directory.")
    return Expectations(count, owners[0][0])


def call_agent(cursor, case):
    prompt = {
        "messages": [{"role": "user", "content": [{"type": "text", "text": case["question"]}]}],
        "stream": False,
    }
    cursor.execute("SELECT SNOWFLAKE.CORTEX.DATA_AGENT_RUN(%s, %s)", (AGENT, json.dumps(prompt)))
    return json.loads(cursor.fetchone()[0])


def save_results(cursor, run_id, results):
    for item in results:
        cursor.execute(SAVE_SQL, (run_id, item.case_id, item.passed, item.elapsed_ms, item.detail))


def read_results(cursor, run_id):
    cursor.execute(READ_SQL, (run_id,))
    return [CaseResult(*row) for row in cursor.fetchall()]
