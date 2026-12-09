"""Version 3: stream sessions into a temporary SQLite file, then run the report SQL in the sandbox."""
import csv, os, sqlite3, tempfile
import psycopg
import memory, sandbox
from report_naive_sql import SQL, URL

CHUNK = 5_000
REPORT_SQL = "SELECT name, day, ROUND(SUM(hours), 2) FROM s GROUP BY name, day ORDER BY name, day"

started = memory.start()
handle, path = tempfile.mkstemp(suffix=".sqlite")   # one private file for this report
os.close(handle)
try:
    lite = sqlite3.connect(path)                     # our own code fills the file: no sandbox needed here
    lite.execute("CREATE TABLE s (name TEXT, day TEXT, hours REAL)")
    with psycopg.connect(URL) as conn:
        with conn.cursor(name="report") as cursor:
            cursor.execute(SQL)
            while chunk := cursor.fetchmany(CHUNK):
                lite.executemany("INSERT INTO s VALUES (?, ?, ?)",
                                 [(n, str(d), float(h)) for n, d, h in chunk])
    lite.commit()
    lite.close()
    rows_written = 0
    partial = "report.csv.partial"
    try:
        with open(partial, "w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["name", "day", "hours"])
            for row in sandbox.rows(path, REPORT_SQL):   # the report SQL runs with all three locks
                writer.writerow(row)
                rows_written += 1
        os.replace(partial, "report.csv")              # only a complete report gets the real name
    finally:
        if os.path.exists(partial):
            os.remove(partial)                         # a stopped report leaves nothing behind
finally:
    os.remove(path)

print(f"{rows_written:,} report rows → report.csv")
memory.report("SANDBOX", started)