"""Refresh the synthetic fixture, evaluate Cortex, and report regression results."""

import logging
from datetime import datetime, timedelta, timezone

from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from airflow.sdk import dag, get_current_context, task

from governed_ai.evaluation import evaluate, load_cases, report_passed
from governed_ai.workflow import call_agent, load_attempts, read_expectations, read_results, save_results

LOG = logging.getLogger(__name__)
CONNECTION_ID = "pipeline_demo_snowflake"


def connect():
    return SnowflakeHook(snowflake_conn_id=CONNECTION_ID).get_conn()


@dag(
    dag_id="governed_ai_toolkit",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    tags=["snowflake", "ai-evaluation"],
)
def governed_workflow():
    @task(retries=1, retry_delay=timedelta(minutes=2))
    def ingest():
        with connect() as connection, connection.cursor() as cursor:
            load_attempts(cursor)
            connection.commit()

    @task(execution_timeout=timedelta(minutes=12))
    def evaluate_agent():
        context = get_current_context()
        cases = load_cases()
        with connect() as connection, connection.cursor() as cursor:
            # Keep writes atomic and use a fresh session for each task.
            connection.autocommit(False)
            expected = read_expectations(cursor)
            results = evaluate(lambda case: call_agent(cursor, case), expected, cases)
            save_results(cursor, context["run_id"], results)
            connection.commit()

    @task
    def report():
        run_id = get_current_context()["run_id"]
        with connect() as connection, connection.cursor() as cursor:
            results = read_results(cursor, run_id)
        for item in results:
            LOG.info("%s | %s | %d ms | %s", item.case_id, item.passed, item.elapsed_ms, item.detail)
        if not report_passed(results, [case["id"] for case in load_cases()]):
            raise ValueError("Evaluation regression or incomplete run. See AI_EVAL_RESULTS.")

    ingest() >> evaluate_agent() >> report()


governed_workflow()
