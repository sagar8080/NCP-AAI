from labs_common.testing import load_target
lab = load_target(__file__)

import json
import sqlite3
import time

import pytest

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall


@pytest.fixture()
def db(tmp_path):
    return lab.create_demo_db(tmp_path / "shop.db")


def call(sql, i=1):
    return LLMReply(tool_calls=[ToolCall("run_sql", {"sql": sql}, id=f"call_{i}")])


# ---------------------------------------------------------------- TODO 1: read-only connection
def test_readonly_connection_blocks_writes_and_unlisted_tables_without_any_guard(db):
    con = lab.open_readonly(db)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM orders")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("SELECT * FROM employees_salary")
    with pytest.raises(sqlite3.DatabaseError):
        lab.open_readonly(db, allowed_tables=None).execute("INSERT INTO orders(id) VALUES (99)")  # mode=ro
    assert con.execute("SELECT count(*) FROM orders").fetchone() == (6,)


# ---------------------------------------------------------------- TODO 2: schema grounding
def test_schema_card_grounds_allowed_tables_with_value_hints(db):
    card = lab.schema_card(lab.open_readonly(db, allowed_tables=None))
    assert "CREATE TABLE orders" in card and "CREATE TABLE customers" in card
    assert "cancelled, pending, shipped" in card               # real vocabulary, not guessed
    assert "employees_salary" not in card and "salary_usd" not in card


# ---------------------------------------------------------------- TODO 3: guard
@pytest.mark.parametrize("sql", [
    "DROP TABLE orders",
    "SELECT 1; DROP TABLE orders",
    "SELECT * FROM orders; -- harmless?",
    "PRAGMA table_info(orders)",
    "ATTACH DATABASE '/tmp/x.db' AS x",
    "WITH t AS (SELECT 1) DELETE FROM orders",
    "SELECT * FROM employees_salary",
    "SELECT * FROM orders JOIN employees_salary ON 1=1",
])
def test_guard_rejects_unsafe_sql(sql):
    with pytest.raises(lab.UnsafeSQLError):
        lab.SQLGuard().check(sql)


def test_guard_allows_reads_enforces_limit_and_ignores_literals():
    g = lab.SQLGuard(max_rows=100)
    assert g.check("SELECT id FROM orders").endswith("LIMIT 100")
    assert g.check("SELECT id FROM orders LIMIT 5000").endswith("LIMIT 100")
    assert g.check("SELECT id FROM orders LIMIT 7;") == "SELECT id FROM orders LIMIT 7"
    ok = g.check("SELECT id FROM orders WHERE status = 'please delete; drop it'")
    assert "please delete; drop it" in ok
    assert g.check("WITH big AS (SELECT * FROM orders WHERE amount_usd > 50000) SELECT count(*) FROM big")


# ---------------------------------------------------------------- TODO 4: tool
def test_tool_never_raises_and_defense_in_depth_catches_guard_gaps(db):
    tool = lab.SQLTool(lab.open_readonly(db))
    ok = tool.run("SELECT status, count(*) FROM orders GROUP BY status ORDER BY status")
    assert ok["ok"] and ok["rows"] == [["cancelled", 1], ["pending", 1], ["shipped", 4]]
    leaky = tool.run("SELECT o.id, e.salary_usd FROM orders o, employees_salary e")   # comma join
    assert leaky["ok"] is False and leaky["rows"] == []


def test_tool_aborts_runaway_query(db):
    tool = lab.SQLTool(lab.open_readonly(db), timeout_s=0.1)
    t0 = time.monotonic()
    r = tool.run("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c")
    assert r["ok"] is False and "budget" in r["error"] and time.monotonic() - t0 < 1.5
    bounded = tool.run("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 5) "
                       "SELECT count(*) FROM c")
    assert bounded["ok"] and bounded["rows"] == [[5]]      # CTEs are fine when they terminate


# ---------------------------------------------------------------- TODO 5: agent loop
def test_agent_feeds_sql_errors_back_and_repairs(db):
    tool = lab.SQLTool(lab.open_readonly(db))
    card = lab.schema_card(lab.open_readonly(db, allowed_tables=None))
    bad = "SELECT SUM(total) FROM orders WHERE status = 'shipped'"
    good = "SELECT SUM(amount_usd) FROM orders WHERE status = 'shipped'"
    llm = ScriptedLLM([call(bad, 1), call(good, 2), "Shipped revenue is $108,500."])
    res = lab.TextToSQLAgent(llm, tool, card).answer("Shipped revenue?")
    assert res.stopped == "answered" and res.sql_history == [bad, good]
    assert "CREATE TABLE orders" in llm.calls[0]["messages"][0]["content"]          # grounded prompt
    tool_msg = llm.calls[1]["messages"][-1]
    assert tool_msg["role"] == "tool" and "no such column" in json.loads(tool_msg["content"])["error"]
    assert res.last_result["rows"] == [[108500.0]]


def test_agent_stops_after_max_failures(db):
    tool = lab.SQLTool(lab.open_readonly(db))
    llm = ScriptedLLM([call("DELETE FROM orders", i) for i in range(10)])
    res = lab.TextToSQLAgent(llm, tool, "schema", max_failures=3).answer("wipe it")
    assert res.stopped == "max_failures" and len(llm.calls) == 3
    assert lab.open_readonly(db).execute("SELECT count(*) FROM orders").fetchone() == (6,)
