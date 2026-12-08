"""
Part 1 - Text-to-SQL agent (reproduction of the dev.to tutorial
"How to Build a Text-to-SQL Agent with Python in 10 Minutes", ported to Pydantic AI v2).

The agent receives a natural-language question, writes a SELECT query against an
in-memory SQLite table `employees`, executes it through the `run_query` tool and
answers from the rows it got back.  Invalid or non-SELECT SQL raises `ModelRetry`,
so the LLM sees the error and tries again.

Usage
    export OPENAI_API_KEY=...            # or any other provider supported by Pydantic AI
    python sql_agent.py                  # runs the three tutorial questions
    python sql_agent.py "Who earns less than 100000?"
    python sql_agent.py --model groq:llama-3.3-70b-versatile -i      # interactive
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sqlite3
from dataclasses import dataclass

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent, ModelRetry, RunContext  # noqa: E402

DEFAULT_MODEL = os.getenv("KGQA_MODEL", "openai:gpt-4o-mini")

# --------------------------------------------------------------------------- database

EMPLOYEES = [
    # name,   department,    salary, hire_date
    ("Alice", "Engineering", 120000, "2023-01-15"),
    ("Bob", "Marketing", 85000, "2023-06-01"),
    ("Carol", "Engineering", 135000, "2022-03-20"),
    ("Dave", "Sales", 90000, "2024-01-10"),
    ("Eve", "Engineering", 110000, "2024-07-01"),
]


def create_database() -> sqlite3.Connection:
    """In-memory SQLite database with the single `employees` table from the tutorial."""
    # tools may run in a worker thread, so allow cross-thread use of the connection
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE employees (
               id         INTEGER PRIMARY KEY,
               name       TEXT,
               department TEXT,
               salary     INTEGER,
               hire_date  TEXT
           )"""
    )
    conn.executemany(
        "INSERT INTO employees (name, department, salary, hire_date) VALUES (?, ?, ?, ?)",
        EMPLOYEES,
    )
    conn.commit()
    return conn


# --------------------------------------------------------------------------- agent


@dataclass
class Deps:
    conn: sqlite3.Connection


SYSTEM_PROMPT = """\
You are a SQL assistant. You answer questions about a company's employees by querying
a SQLite database.

Schema:
  employees(id INTEGER PRIMARY KEY, name TEXT, department TEXT, salary INTEGER,
            hire_date TEXT  -- ISO format 'YYYY-MM-DD')

Rules:
- For every question write ONE SQLite SELECT query and execute it with the `run_query` tool.
- Never answer from your own knowledge; use only the rows returned by the tool.
- If the tool reports an error, fix the query and call the tool again.
- Finish with a short natural-language answer, followed by the SQL you used.
"""

agent = Agent(
    DEFAULT_MODEL,
    deps_type=Deps,
    instructions=SYSTEM_PROMPT,
    retries=3,
    defer_model_check=True,  # lets the module be imported without an API key
)


@agent.tool
def run_query(ctx: RunContext[Deps], sql: str) -> dict:
    """Execute a read-only SQL SELECT query against the employees database.

    Args:
        sql: a single SQLite SELECT statement.
    """
    if not sql.strip().lower().startswith(("select", "with")):
        raise ModelRetry("Only SELECT queries are allowed. Rewrite the query as a SELECT.")
    try:
        rows = ctx.deps.conn.execute(sql).fetchall()
    except sqlite3.Error as exc:
        raise ModelRetry(f"SQLite error: {exc}. Fix the query and try again.") from exc
    return {"sql": sql, "row_count": len(rows), "rows": [dict(r) for r in rows]}


# --------------------------------------------------------------------------- CLI

TUTORIAL_QUESTIONS = [
    "Who earns the most?",
    "How many engineers are there?",
    "Who was hired in 2024?",
]


async def ask(question: str, deps: Deps, model: str | None = None) -> str:
    result = await agent.run(question, deps=deps, model=model)
    return result.output


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question", nargs="*", help="question in natural language")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Pydantic AI model string")
    parser.add_argument("-i", "--interactive", action="store_true")
    args = parser.parse_args()

    deps = Deps(conn=create_database())
    questions = [" ".join(args.question)] if args.question else ([] if args.interactive else TUTORIAL_QUESTIONS)

    for q in questions:
        print(f"\nQ: {q}\nA: {await ask(q, deps, args.model)}")

    if args.interactive:
        while (q := input("\nQuestion (empty to quit): ").strip()):
            print(f"A: {await ask(q, deps, args.model)}")


if __name__ == "__main__":
    asyncio.run(main())
