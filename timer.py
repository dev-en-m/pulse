import sys, time, psycopg
from typing import LiteralString, cast

URL = "postgresql://pulse_reader:reader@localhost:5432/acme"
sql = cast(LiteralString, sys.argv[1])
with psycopg.connect(URL) as conn:
    start = time.perf_counter()
    rows = conn.execute(sql).fetchall()
    print(f"{len(rows)} rows in {(time.perf_counter() - start) * 1000:.0f} ms")