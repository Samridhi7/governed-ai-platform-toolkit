---
name: add-agent-evaluation
description: Add a reproducible answer, citation, or ambiguity check for the Pipeline Analytics Assistant.
---

# Add an agent evaluation

Use this skill when extending the local fixture or investigating an assistant regression.

1. Open `governed_ai/data/cases.json`, `governed_ai/evaluation.py`, and the corresponding reference logic in `governed_ai/workflow.py`.
2. Pick a question and state what a correct answer must do. For numbers, define an independent read-only query. For documents, specify the expected runbook and supporting passage. For ambiguity, specify what the user needs to clarify.
3. Give the case a stable ID. Reuse an existing check where its expectations match. If you need a new one, test a passing example and an example that should fail.
4. Run the offline evaluator and unit tests. Summarize what the check covers and which live validation is still pending.
5. Only start live runs when the operator has configured the demo account and requests a Snowflake test. Keep credentials out of the repository and use the supplied synthetic data.
