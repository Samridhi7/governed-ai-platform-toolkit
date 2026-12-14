---
name: draft-semantic-view
description: Design a Snowflake semantic view with explicit grain, metrics, dimensions, and relationship checks.
---

# Draft a semantic view

1. Start from `templates/semantic_view.sql`. Write down the user question and the meaning of one row in each source.
2. Check the key and the join cardinality. For a dimension join, test that each fact row has at most one match.
3. Define the metric and its time or status filters in plain language. For pipeline failures, decide whether you mean attempts or runs with a final failed status.
4. Add an independent query over physical data. Include a recovered retry and an unfinished run when those affect the metric.
5. Draft the semantic view and a sample query that uses metrics and dimensions from both tables. Summarize expected results for review before running any DDL.
