"""Version 1: load every session into Python, then add up in Python."""
import psycopg
import memory
from report_naive_sql import SQL, URL

started = memory.start()
with psycopg.connect(URL) as conn:
    rows = [{"name": n, "day": d, "hours": float(h)} for n, d, h in conn.execute(SQL).fetchall()]

totals: dict[tuple, float] = {}
for row in rows:
    key = (row["name"], row["day"])
    totals[key] = totals.get(key, 0) + row["hours"]

print(f"{len(rows):,} sessions → {len(totals):,} report rows, {sum(totals.values()):,.1f} hours")
memory.report("NAIVE", started)