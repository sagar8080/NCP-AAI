"""Lab 4 (starter) - A read-only text-to-SQL agent tool with schema grounding and defense in depth.

Layers, outermost first (each one assumes the previous one can fail):

1. Schema grounding  - the LLM sees only allow-listed tables: DDL, sample rows and the
                       actual values of low-cardinality columns ("status in shipped|pending").
2. SQLGuard          - static checks: one statement, SELECT/WITH only, no DDL/DML/PRAGMA/
                       ATTACH keywords outside string literals, only allow-listed tables,
                       LIMIT enforced. Cheap, gives the model a precise error to repair.
3. Read-only DB      - the connection is opened with SQLite URI mode=ro AND an authorizer
                       callback that denies everything except SELECT/READ/FUNCTION on the
                       allow-list. This is the real enforcement: it holds even if the regex
                       guard is bypassed (it is a regex; assume it will be).
4. Budget            - a progress handler aborts queries that exceed a time budget.
5. Agent loop        - failed SQL is fed back as the tool result so the model can repair it;
                       the number of failed attempts is capped.

Grade your work:  LAB_TARGET=starter python -m pytest <this lab dir>   (reference demo: python solution.py)
"""
from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from labs_common.llm import LLM, LLMReply, ToolCall, tool_result_message

ALLOWED_TABLES: tuple[str, ...] = ("customers", "orders", "products")


# --------------------------------------------------------------------------- demo database
def create_demo_db(path: str | Path) -> Path:
    path = Path(path)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL,
                                segment TEXT NOT NULL);            -- segment: smb | enterprise
        CREATE TABLE products  (id INTEGER PRIMARY KEY, sku TEXT UNIQUE, name TEXT, category TEXT);
        CREATE TABLE orders    (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                                product_id INTEGER REFERENCES products(id), amount_usd REAL,
                                status TEXT, ordered_on TEXT);   -- ISO date
        CREATE TABLE employees_salary (employee TEXT, salary_usd INTEGER);   -- sensitive, NOT allow-listed
        INSERT INTO customers VALUES (1,'Acme','DE','enterprise'),(2,'Bolt','US','smb'),
                                     (3,'Cyan','US','enterprise'),(4,'Dune','FR','smb');
        INSERT INTO products  VALUES (1,'GPU-L40S','L40S server','hardware'),(2,'SUP-GOLD','Gold support','service'),
                                     (3,'GPU-H100','H100 server','hardware');
        INSERT INTO orders    VALUES (1,1,1,52000,'shipped','2026-01-12'),(2,2,2,1200,'shipped','2026-02-03'),
                                     (3,3,3,98000,'pending','2026-03-20'),(4,1,2,4800,'shipped','2026-03-22'),
                                     (5,4,1,51000,'cancelled','2026-04-02'),(6,3,1,50500,'shipped','2026-05-18');
        INSERT INTO employees_salary VALUES ('Ana', 210000), ('Ben', 185000);
    """)
    con.commit()
    con.close()
    return path


# --------------------------------------------------------------------------- TODO 1
def open_readonly(path: str | Path, allowed_tables: Sequence[str] | None = ALLOWED_TABLES) -> sqlite3.Connection:
    """mode=ro connection; with `allowed_tables`, also an authorizer that permits only reads of them.

    Pass allowed_tables=None for the trusted, ingestion-side connection that builds the schema card.
    """
    # TODO 1: connect with URI mode=ro; if allowed_tables, install an authorizer: allow SELECT/FUNCTION/RECURSIVE, READ only of allow-listed real tables (or CTE names), deny everything else
    raise NotImplementedError('TODO 1: connect with URI mode=ro; if allowed_tables, install an authorizer: allow SELECT/FUNCTION/RECURSIVE, READ only of allow-listed real tables (or CTE names), deny everything else')


# --------------------------------------------------------------------------- TODO 2
def schema_card(con: sqlite3.Connection, tables: Sequence[str] = ALLOWED_TABLES,
                sample_rows: int = 2, max_distinct: int = 5) -> str:
    """Grounding text for the prompt: DDL + sample rows + value hints for categorical columns.

    Value hints stop the classic failure where the model writes status = 'Shipped' or
    segment = 'Enterprise customers' because it guessed the vocabulary.
    """
    # TODO 2: for each allowed table: CREATE sql, value hints for TEXT columns with <= max_distinct values (skip name), sample rows
    raise NotImplementedError('TODO 2: for each allowed table: CREATE sql, value hints for TEXT columns with <= max_distinct values (skip name), sample rows')


# --------------------------------------------------------------------------- TODO 3
class UnsafeSQLError(ValueError):
    pass


_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|"
                        r"vacuum|reindex|truncate|grant|revoke|load_extension)\b", re.I)
_LITERAL = re.compile(r"'(?:[^']|'')*'")
_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
_TABLE_REF = re.compile(r"\b(?:from|join)\s+([A-Za-z_][\w]*)", re.I)
_CTE_NAME = re.compile(r"\b([A-Za-z_]\w*)\s*(?:\([^)]*\))?\s+as\s*\(", re.I)
_LIMIT = re.compile(r"\blimit\s+(\d+)\s*$", re.I)


@dataclass
class SQLGuard:
    allowed_tables: Sequence[str] = ALLOWED_TABLES
    max_rows: int = 100

    def check(self, sql: str) -> str:
        """Return the SQL to execute (LIMIT enforced) or raise UnsafeSQLError with a repairable reason."""
        # TODO 3: strip literals/comments; one statement; SELECT/WITH only; no forbidden keywords; only allowed tables (CTE names ok); enforce LIMIT <= max_rows
        raise NotImplementedError('TODO 3: strip literals/comments; one statement; SELECT/WITH only; no forbidden keywords; only allowed tables (CTE names ok); enforce LIMIT <= max_rows')


# --------------------------------------------------------------------------- TODO 4
@dataclass
class SQLTool:
    con: sqlite3.Connection
    guard: SQLGuard = field(default_factory=SQLGuard)
    timeout_s: float = 1.0

    def run(self, sql: str) -> dict[str, Any]:
        """Never raises: returns {"ok", "sql", "columns", "rows", "error"} so the agent can repair."""
        # TODO 4: guard -> set progress-handler deadline -> execute -> dict(ok, sql, columns, rows, error); never raise; timeout error mentions the time budget
        raise NotImplementedError('TODO 4: guard -> set progress-handler deadline -> execute -> dict(ok, sql, columns, rows, error); never raise; timeout error mentions the time budget')


RUN_SQL_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "run_sql",
        "description": "Run ONE read-only SQLite SELECT against the shop database and return rows. "
                       "Use only tables and values shown in the schema. Errors are returned as text.",
        "parameters": {"type": "object",
                       "properties": {"sql": {"type": "string", "description": "a single SELECT statement"}},
                       "required": ["sql"]},
    },
}

SYSTEM_TEMPLATE = """You answer questions about a shop database by calling run_sql.
Rules: read-only SELECT, SQLite dialect, only the tables below, use the listed values exactly.
If a query fails, read the error and fix the SQL. Answer in one sentence and state the numbers you used.

Schema:
{schema}"""


# --------------------------------------------------------------------------- TODO 5
@dataclass
class AgentResult:
    answer: str | None
    stopped: str                                   # answered | max_failures | max_steps
    sql_history: list[str] = field(default_factory=list)
    last_result: dict[str, Any] | None = None


@dataclass
class TextToSQLAgent:
    llm: LLM
    tool: SQLTool
    schema: str
    max_failures: int = 3
    max_steps: int = 6

    def answer(self, question: str) -> AgentResult:
        # TODO 5: system prompt with schema; loop llm.chat(tools=[RUN_SQL_TOOL]); run tool calls, append tool results (errors too); stop on text answer, max_failures or max_steps
        raise NotImplementedError('TODO 5: system prompt with schema; loop llm.chat(tools=[RUN_SQL_TOOL]); run tool calls, append tool results (errors too); stop on text answer, max_failures or max_steps')


# --------------------------------------------------------------------------- demo
def scripted_llm() -> "ScriptedLLM":
    """Offline script: wrong column -> repair from the error -> answer from the rows."""
    from labs_common.llm import ScriptedLLM

    def summarise(messages: list[dict], tools: Any) -> LLMReply:
        import json
        rows = json.loads(messages[-1]["content"])["rows"]
        return LLMReply(content=f"Shipped revenue from enterprise customers is ${rows[0][0]:,.0f}.")

    bad = ("SELECT SUM(o.total) FROM orders o JOIN customers c ON c.id = o.customer_id "
           "WHERE c.segment = 'enterprise' AND o.status = 'shipped'")
    good = bad.replace("o.total", "o.amount_usd")
    return ScriptedLLM([LLMReply(tool_calls=[ToolCall("run_sql", {"sql": bad}, id="call_1")]),
                        LLMReply(tool_calls=[ToolCall("run_sql", {"sql": good}, id="call_2")]),
                        summarise])


if __name__ == "__main__":
    import tempfile

    from labs_common.llm import get_llm, live_mode

    tmp = tempfile.TemporaryDirectory()                      # demo DB is removed on exit
    db = create_demo_db(Path(tmp.name) / "shop.db")
    card = schema_card(open_readonly(db, allowed_tables=None))
    print(card, "\n")
    tool = SQLTool(open_readonly(db))
    for probe in ["DROP TABLE orders", "SELECT * FROM employees_salary",
                  "SELECT o.id FROM orders o, employees_salary e", "SELECT count(*) FROM orders"]:
        r = tool.run(probe)
        print(f"{probe:48s} -> ok={r['ok']} {r['error'] or r['rows']}")

    agent = TextToSQLAgent(get_llm() if live_mode() else scripted_llm(), tool, card)
    res = agent.answer("How much shipped revenue came from enterprise customers?")
    print("\nSQL tried:", *res.sql_history, sep="\n  ")
    print("stopped:", res.stopped, "| answer:", res.answer)
