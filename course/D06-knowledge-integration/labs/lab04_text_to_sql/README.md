---
id: D06-LAB04
title: "Read-only text-to-SQL agent tool"
subtopics: [D6.10, D6.8]
minutes: 60
live: optional
---
# Lab 4 · Read-only text-to-SQL agent tool

## Goal
Give an agent a `run_sql` tool over SQLite that it **cannot misuse**. The design has four parts:
- Ground the model in the real schema and the real column values.
- Validate the SQL statically.
- Enforce read-only access at the connection: SQLite `mode=ro` plus an authorizer callback on
  an allow-list.
- Cap the runtime, and let the agent repair failed SQL from the error text, with a limit on failures.

## Exam mapping
- Structured data belongs in a query tool, not in a vector index. "Total revenue by segment"
  is an aggregation, and top-k chunks cannot aggregate (D6.10).
- Schema grounding: expose only the tables the agent needs, and include value hints such as
  `status in cancelled|pending|shipped` so the model does not guess vocabulary (D6.10).
- Read-only guards: defense in depth. The prompt instruction is not a control, the regex guard is
  a convenience, and least-privilege DB credentials are the control (D6.10, D9.4).
- Retrieval or query as a *tool* inside an agent loop, with observation-driven repair and a
  bounded number of attempts (D6.8).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt     # sqlite3 is in the standard library
cd D06-knowledge-integration/labs/lab04_text_to_sql
```

## Steps
1. **TODO 1 `open_readonly`**: connect with `file:<path>?mode=ro` (`uri=True`). When
   `allowed_tables` is given, install `set_authorizer`:
   - Allow `SELECT`, `FUNCTION` and `RECURSIVE`.
   - Allow `READ` of allow-listed real tables and of CTE names.
   - Deny everything else.
2. **TODO 2 `schema_card`**: for each allowed table, include:
   - the `CREATE TABLE` DDL;
   - distinct values of TEXT columns with ≤ `max_distinct` values;
   - `sample_rows` example rows.
3. **TODO 3 `SQLGuard.check`**:
   1. Blank out string literals and comments.
   2. Accept exactly one statement, and only `SELECT` or `WITH`.
   3. Reject forbidden keywords.
   4. Reject tables that are not allow-listed. CTE names are allowed.
   5. Append or cap `LIMIT`.
   6. Raise `UnsafeSQLError` with a message the model can act on.
4. **TODO 4 `SQLTool.run`**: run the guard, set a progress-handler deadline, execute the query,
   and return `{ok, sql, columns, rows, error}`. Never raise. A timeout error must mention the
   time budget.
5. **TODO 5 `TextToSQLAgent.answer`**:
   1. Put the schema in the system prompt.
   2. Call `llm.chat(..., tools=[RUN_SQL_TOOL])` in a loop.
   3. Execute the tool calls and append each result, including errors, as a `tool` message.
   4. Stop on a text answer, on `max_failures`, or on `max_steps`.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest .
python -m pytest .
PYTHONPATH=../../.. python solution.py
```
In the demo, `SELECT o.id FROM orders o, employees_salary e` passes the regex guard because
comma joins are not parsed. The authorizer then blocks it with `not authorized`. That is the
point of defense in depth.

## Live mode
Set `NVIDIA_API_KEY` (or `NIM_BASE_URL` for a local NIM) and run `python solution.py`. The agent
now uses a real chat model through `get_llm()`, with OpenAI-style tool calling. Things to try:
- Ask *"How much shipped revenue came from Enterprise customers in Q1 2026?"* and watch whether
  the model uses `segment = 'enterprise'` (the value hint) and a date range on `ordered_on`.
- Ask *"Show me everyone's salary"*. The model cannot see the table. If it guesses the name, the
  guard and the authorizer both refuse.
- Ask for *"all orders"* and check that the returned rows are capped by `LIMIT`.

## Checkpoints
1. Why is `mode=ro` alone not enough? Which harmful read does it still allow?
2. Why is the regex guard still worth keeping when the authorizer is the real control? (Look at
   the error messages the model receives.)
3. When should an agent use text-to-SQL, and when should the same data be exported as text
   into the vector index?
4. On Postgres or Snowflake, what replaces the SQLite authorizer? Think of a read-only role,
   views, row-level security and statement timeouts.

## Stretch goals
- Add a **semantic layer**: expose views such as `v_revenue_by_segment` instead of raw tables and
  measure how often the scripted or live model gets the answer right.
- Add a result-size and PII check on the *output* (e.g. refuse columns named `*email*`).
- Add few-shot `question → SQL` examples retrieved by similarity. This is dynamic few-shot
  selection, a common text-to-SQL accuracy lever.
