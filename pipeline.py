"""Pulse's fixed path: at most 3 LLM calls for each question."""
from datetime import date

from langfuse import get_client, observe
from charts import choose_chart
from llm import ask_llm

MAX_CALLS = 3

langfuse = get_client()

class BudgetExceeded(RuntimeError):
    pass

class CallBudget:
    def __init__(self, limit: int = MAX_CALLS):
        self.limit = limit
        self.used = 0

    async def ask(self, system: str, user: str, name: str) -> str:
        if self.used >= self.limit:
            raise BudgetExceeded(f"LLM call {self.used + 1} is over the budget of {self.limit}")
        self.used += 1
        return await ask_llm(system, user, name=f"llm {self.used}: {name}")


ROUTE_PROMPT = """You sort questions for a workforce analytics app.
Reply with exactly one word:
data   - the question asks about hours, people, apps or sessions
help   - the question asks what the app can do
refuse - anything else"""

ROUTES = {"data", "help", "refuse"}

@observe()
async def route(budget: CallBudget, question: str) -> str:
    word = (await budget.ask(ROUTE_PROMPT, question, name="route")).strip().lower().strip(".")
    return word if word in ROUTES else "refuse"  # code decides what an unknown reply means


# ---- Step 2: SQL with one retry ----
import psycopg
from decimal import Decimal
from typing import LiteralString, cast
from guard import UnsafeSQL, apply_guardrails, validate_sql
from schema import get_schema

READER_URL = "postgresql://pulse_reader:reader@localhost:5432/{tenant}"

SQL_PROMPT = """You write one PostgreSQL SELECT query for a workforce analytics app.
Database schema:
{schema}

Rules:
- Hours worked = SUM(EXTRACT(EPOCH FROM ended_at - started_at)) / 3600.
- An app is productive when apps.productive = true.
- Today is {today}.
- "Last week" or "last 7 days" means: started_at >= now() - interval '7 days'.
- Always filter sessions on started_at. If the question gives no time range, use the last 30 days.
- Return only the SQL. No explanation, no markdown."""

def clean(reply: str) -> str:
    sql = reply.strip()
    return sql.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()

@observe()
async def write_sql(budget: CallBudget, tenant: str, question: str) -> str:
    system = SQL_PROMPT.format(schema=get_schema(tenant), today=date.today())
    sql = clean(await budget.ask(system, question, name="sql"))
    try:
        return apply_guardrails(validate_sql(sql))
    except UnsafeSQL as reason:  # one retry: show the LLM its SQL and the reason
        retry = f"{question}\n\nYour last SQL was refused.\nSQL: {sql}\nReason: {reason}\nWrite a new query."
        return apply_guardrails(validate_sql(clean(await budget.ask(system, retry, name="sql retry"))))

def to_json_value(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    return str(value)

@observe(capture_output=False)  # 500 rows are too big for a trace
def run_sql(tenant: str, sql: str) -> tuple[list[str], list[list]]:
    with psycopg.connect(READER_URL.format(tenant=tenant)) as conn:
        cursor = conn.execute(cast(LiteralString, sql))
        columns = [c.name for c in cursor.description or ()]
        rows = [[to_json_value(v) for v in row] for row in cursor.fetchall()]
    langfuse.update_current_span(output={"columns": columns, "row_count": len(rows)})
    return columns, rows

# ---- Step 3: the answer, and the whole path ----
import json

ANSWER_PROMPT = """You answer a manager's question in 1 or 2 short sentences.
Start with the answer. Use only the numbers in the rows, rounded to 1 decimal.
The SQL is only for you: it shows what the numbers measure.
Do not describe the SQL, the calculation or the time window.
Do not guess about things that the rows do not show.

Example:
Question: How many hours did the team spend on Figma last week?
Answer: The team spent 812.4 hours on Figma last week."""

HELP_TEXT = "I answer questions about your team's work data: hours, people, apps and sessions."
REFUSE_TEXT = "I can only answer questions about your team's work data."

def template_answer(columns: list[str], rows: list[list]) -> str:
    if not rows:
        return "No data matches this question."
    first = ", ".join(f"{c}: {v}" for c, v in zip(columns, rows[0]))
    return f"Found {len(rows)} rows. First row: {first}."

@observe()
async def answer(tenant: str, question: str) -> dict:
    budget = CallBudget()
    kind = await route(budget, question)                     # call 1
    if kind != "data":
        text = HELP_TEXT if kind == "help" else REFUSE_TEXT
        return {"route": kind, "answer": text, "calls": budget.used}
    sql = await write_sql(budget, tenant, question)          # call 2 (+ retry = call 3)
    columns, rows = run_sql(tenant, sql)
    if budget.used < budget.limit:                           # call 3, if the budget allows
        data = json.dumps({"columns": columns, "rows": rows[:20]})
        text = await budget.ask(ANSWER_PROMPT, f"Question: {question}\nSQL: {sql}\nResult: {data}", name="answer")
    else:
        text = template_answer(columns, rows)
    return {"route": kind, "sql": sql, "columns": columns, "rows": rows,
            "answer": text, "calls": budget.used, "chart": choose_chart(columns, rows)}