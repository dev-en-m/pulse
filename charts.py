"""Code chooses the chart from the shape of the result. No LLM."""
from datetime import datetime

MAX_BARS = 30

def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def is_date(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        return False

def choose_chart(columns: list[str], rows: list[list]) -> dict:
    # id columns are for joins, not for people to read
    keep = [i for i, c in enumerate(columns) if c != "id" and not c.endswith("_id")]
    columns = [columns[i] for i in keep]
    rows = [[row[i] for i in keep] for row in rows]

    if len(rows) == 1 and len(columns) == 1 and is_number(rows[0][0]):
        return {"type": "number", "label": columns[0], "value": rows[0][0]}
    if len(columns) == 2 and rows and all(is_number(r[1]) for r in rows):
        labels = [r[0] for r in rows]
        values = [r[1] for r in rows]
        if len(rows) == 1:  # one winner: show it as a big number with its name
            return {"type": "number", "label": f"{labels[0]} · {columns[1]}", "value": values[0]}
        if all(is_date(x) for x in labels):
            return {"type": "line", "x": columns[0], "y": columns[1], "labels": labels, "values": values}
        if all(isinstance(x, str) for x in labels) and len(rows) <= MAX_BARS:
            return {"type": "bar", "x": columns[0], "y": columns[1], "labels": labels, "values": values}
    return {"type": "table", "columns": columns, "rows": rows}