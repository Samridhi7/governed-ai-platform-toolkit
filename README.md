# Governed AI Platform Toolkit

Access, monitoring, and scheduled regression checks for the **Snowflake Engineering Analytics Assistant**. The toolkit uses a synthetic dataset so an engineer can reproduce the demo and see what happens when an agent gives the wrong result.

## Start here

Use Python 3.11 or newer to run the offline tests and demo. These commands require neither account credentials nor third-party dependencies.

```sh
python3 -m unittest discover -s tests -v
python3 -m governed_ai.preview
python3 -m governed_ai.preview --simulate-regression
python3 -m governed_ai.gateway --account sample-demo --model openai-gpt-5 --dry-run
```

The normal preview passes all five cases. The simulated regression intentionally exits with status 1. It returns the wrong Orders count with a correct citation so you can see how the evaluation reports the failure.

## What the toolkit does

| Part | What it covers |
| --- | --- |
| Cortex AI Gateway | A Python command sends a synthetic prompt through the managed endpoint. Caller and monitoring roles have different gateway privileges, and the model policy controls access to individual models. |
| Observability and usage | SQL reads gateway traces, counts metered usage, sums credits, and separately reports the stored Cortex Agent's token credits. |
| Airflow | A daily workflow refreshes synthetic attempt rows, compares Cortex answers with independent SQL and evidence checks, and publishes results to Snowflake. |
| Reusable handoff | Semantic SQL template, two Cortex Code skills, evaluation utilities, a runbook, and an engineering walkthrough for setup, findings, and tradeoffs. |

The Gateway CLI makes a model-inference call. The Airflow DAG uses `DATA_AGENT_RUN` to evaluate the stored Cortex Agent. Each path has its own usage query.

## Configure the live demo

1. Complete the companion assistant's Snowflake setup and validate its semantic and search results. This creates `PIPELINE_AGENT_DEMO.DEMO`, `PIPELINE_AGENT_WH`, and `PIPELINE_ASSISTANT`.
2. Run [the setup SQL](sql/01_setup.sql) to create `AI_EVAL_RESULTS`. Have an administrator and the demo owner apply [the role setup](sql/02_roles.sql) under the roles indicated in the file. Assign the roles to the intended demo identities.
3. In a development account, review [the model access example](sql/02b_model_access_example.sql), choose an approved model, and check the caller's effective access, including inherited grants. A grant to one model does not remove access inherited through PUBLIC. Verify both an allowed request and a denied request if demonstrating model isolation.
4. For trace queries, use a monitoring identity with the required account usage and warehouse access. Run [the monitoring SQL](sql/03_monitoring.sql). The trace captures request activity. Metered credit reporting can appear on a different schedule.

### Send a gateway request

Set `SNOWFLAKE_GATEWAY_PAT` in your local environment or secret manager to a short-lived PAT scoped to the gateway caller. Verify the endpoint with `DESCRIBE AI GATEWAY SNOWFLAKE` and choose a Chat Completions model your role can use.

```sh
python -m governed_ai.gateway --account your-org-your-account --model openai-gpt-5
```

The command reports the model and response usage. To verify model policy, repeat with a known available model that the caller is expected to be denied. Capture the outcome after grant changes have propagated.

### Schedule evaluations with Airflow

For a local Airflow 3 sandbox, use Python 3.12 and Airflow's matching constraints file.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
AIRFLOW_VERSION=3.4.0
AIRFLOW_CONSTRAINTS="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.12.txt"
python -m pip install "apache-airflow[snowflake]==${AIRFLOW_VERSION}" --constraint "$AIRFLOW_CONSTRAINTS"
python -m pip install -e .
export AIRFLOW_HOME="$PWD/.airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow standalone
```

In Airflow, create a connection called `pipeline_demo_snowflake` of type **Snowflake**. Set the demo login, schema `DEMO`, account identifier, database `PIPELINE_AGENT_DEMO`, warehouse `PIPELINE_AGENT_WH`, and role `PIPELINE_AI_EVALUATOR`. Use credentials from Airflow Connections or your secret manager. The provider supports key-pair authentication and PAT, with the configuration documented below.

Open `governed_ai_toolkit` and trigger a manual run. The DAG is paused when created. Unpause it to enable the daily **02:00 UTC** schedule. Airflow first inserts missing synthetic attempts, then runs the five evaluation cases, then checks that every result is present and passed. Use [the evaluation report](sql/04_evaluation_report.sql) to see the elapsed time and failure details.

Check the evaluator role can invoke the agent, read both source datasets used by Analyst, and access Cortex Search. If you change or replace agent objects, verify the evaluator grants before running the DAG again.

## Reuse and document

- [Semantic-view SQL template](templates/semantic_view.sql)
- [Cortex Code skill for evaluation cases](.cortex/skills/add-agent-evaluation/SKILL.md)
- [Cortex Code skill for drafting semantic views](.cortex/skills/draft-semantic-view/SKILL.md)
- [Reusable evaluation cases](governed_ai/data/cases.json)
- [Runbook for task and gateway failures](docs/runbook.md)
- [Engineering demo and reproducible findings](docs/demo.md)

## References

[Snowflake AI Gateway](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-ai-gateway) · [Model access control](https://docs.snowflake.com/en/user-guide/snowflake-cortex/governance-and-availability/model-access-control) · [Cortex Code skills](https://docs.snowflake.com/en/user-guide/cortex-code/extensibility) · [Airflow quick start](https://airflow.apache.org/docs/apache-airflow/stable/start.html) · [Airflow Snowflake connection](https://airflow.apache.org/docs/apache-airflow-providers-snowflake/stable/connections/snowflake.html)
