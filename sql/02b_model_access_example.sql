-- Review and run these statements as an administrator in a sandbox.
-- Pick an available model with the Chat Completions interface.
USE ROLE ACCOUNTADMIN;
SHOW APPLICATION ROLES LIKE 'CORTEX-MODEL%' IN APPLICATION SNOWFLAKE;
SHOW GRANTS TO ROLE PIPELINE_GATEWAY_CALLER;
SHOW GRANTS TO ROLE PUBLIC;
SHOW GRANTS TO APPLICATION ROLE SNOWFLAKE.PUBLIC;

-- Example after confirming this role exists and the model is approved:
-- GRANT APPLICATION ROLE SNOWFLAKE."CORTEX-MODEL-ROLE-OPENAI-GPT-5" TO ROLE PIPELINE_GATEWAY_CALLER;

-- An explicit model grant is additive. Confirm the caller does not inherit
-- additional access through PUBLIC or a parent role before claiming isolation.
-- Follow Snowflake's model access guide if account-wide policy must change.
-- Run allow and deny verification from the caller's identity using the gateway CLI.
