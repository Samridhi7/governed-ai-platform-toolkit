-- Adapt this template in a development schema. The sample identifiers below
-- match the companion project. Run its data setup before trying the example.
USE SCHEMA PIPELINE_AGENT_DEMO.DEMO;

CREATE OR REPLACE SEMANTIC VIEW PIPELINE_METRICS_TEMPLATE
    TABLES (
        events AS FINAL_PIPELINE_RUNS PRIMARY KEY (RUN_ID),
        pipeline AS PIPELINES PRIMARY KEY (PIPELINE_ID)
    )
    RELATIONSHIPS (
        event_to_pipeline AS events(PIPELINE_ID) REFERENCES pipeline(PIPELINE_ID)
    )
    DIMENSIONS (
        pipeline.pipeline_name AS PIPELINE_NAME,
        pipeline.owner_team AS OWNER_TEAM,
        events.finished_date AS FINISHED_DATE
    )
    METRICS (
        events.total_completed_runs AS COUNT(RUN_ID)
            COMMENT = 'Counts each completed pipeline run once.',
        events.failed_runs AS SUM(IFF(FINAL_STATUS = 'FAILED', 1, 0))
            COMMENT = 'Counts completed runs whose final status is FAILED.'
    )
    COMMENT = 'Semantic view template for events at one row per completed run.';

-- Check the event grain and key before trusting a metric.
SELECT RUN_ID, COUNT(*) AS ROWS_PER_RUN
FROM FINAL_PIPELINE_RUNS
GROUP BY RUN_ID HAVING ROWS_PER_RUN > 1;

-- Try a multi-table question through the semantic relationship.
SELECT * FROM SEMANTIC_VIEW(
    PIPELINE_METRICS_TEMPLATE
    DIMENSIONS pipeline.owner_team
    METRICS events.total_completed_runs, events.failed_runs
);
