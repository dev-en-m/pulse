"""Lock 1: allow only one plain SELECT that reads our own tables."""
from typing import cast

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

ALLOWED_TABLES = {"users", "apps", "sessions"}
FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
             exp.Alter, exp.Command, exp.Into)

class UnsafeSQL(ValueError):
    pass

def validate_sql(sql: str) -> str:
    try:
        statements = sqlglot.parse(sql, dialect="postgres")
    except SqlglotError:
        raise UnsafeSQL("Not valid SQL")
    if len(statements) != 1:
        raise UnsafeSQL("Only one statement is allowed")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise UnsafeSQL("Only SELECT is allowed")
    for node in tree.find_all(*FORBIDDEN):
        raise UnsafeSQL(f"{type(node).__name__} is not allowed")
    cte_names = {cte.alias for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if table.catalog:  # "globex.public.users": a database name
            raise UnsafeSQL(f"Database name not allowed: {table.catalog}")
        if table.db not in ("", "public"):  # "pg_catalog.users": another schema
            raise UnsafeSQL(f"Schema not allowed: {table.db}")
        if table.name not in ALLOWED_TABLES | cte_names:
            raise UnsafeSQL(f"Table not allowed: {table.name}")
    for func in tree.find_all(exp.Anonymous):
        raise UnsafeSQL(f"Function not allowed: {func.name}")
    return sql

MAX_ROWS = 500

def apply_guardrails(sql: str) -> str:
    """Make a safe query cheap: it must use a date range, and it gets a LIMIT."""
    tree = cast(exp.Query, sqlglot.parse_one(sql, dialect="postgres"))
    uses_sessions = any(t.name == "sessions" for t in tree.find_all(exp.Table))
    lower_bounds = set()  # columns that have a "from this date" limit
    for where in tree.find_all(exp.Where):
        for compare in where.find_all(exp.GT, exp.GTE, exp.Between):
            lower_bounds |= {c.name for c in compare.this.find_all(exp.Column)}
        for compare in where.find_all(exp.LT, exp.LTE):  # date <= started_at
            lower_bounds |= {c.name for c in compare.expression.find_all(exp.Column)}
    if uses_sessions and "started_at" not in lower_bounds:
        raise UnsafeSQL("Add a date range: filter sessions on started_at")
    limit = tree.args.get("limit")
    if limit is None or not limit.expression.is_int or int(limit.expression.name) > MAX_ROWS:
        tree = tree.limit(MAX_ROWS)
    return tree.sql(dialect="postgres")