import os, sqlite3, tempfile
from sandbox import SandboxError, run

handle, path = tempfile.mkstemp(suffix=".sqlite"); os.close(handle)
setup = sqlite3.connect(path)
setup.execute("CREATE TABLE s (name TEXT, day TEXT, hours REAL)")
rows = [("asha", "2026-12-01", 2.5), ("ben", "2026-12-01", 3.0), ("asha", "2026-12-02", 1.5)] * 1000
setup.executemany("INSERT INTO s VALUES (?, ?, ?)", rows)
setup.commit(); setup.close()

ATTACKS = {
    "write":        "DELETE FROM s",
    "new table":    "CREATE TABLE x (a)",
    "attach":       "ATTACH DATABASE '/tmp/pwn.php' AS pwn",
    "vacuum into":  "VACUUM INTO '/tmp/pwn2.php'",
    "pragma":       "PRAGMA writable_schema = ON",
    "schema peek":  "SELECT sql FROM sqlite_master",
    "odd function": "SELECT load_extension('evil')",
    "endless loop": "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT count(*) FROM n",
    "huge join":    "SELECT count(*) FROM s a, s b, s c",
    "hidden BOM":   "\ufeffATTACH DATABASE '/tmp/pwn3.php' AS pwn",
}
GOOD = {
    "totals":  "SELECT name, ROUND(SUM(hours), 1) FROM s GROUP BY name ORDER BY name",
    "per day": "WITH d AS (SELECT day, SUM(hours) AS h FROM s GROUP BY day) SELECT day, h FROM d ORDER BY day",
}

for name, sql in ATTACKS.items():
    try:
        run(path, sql)
        print(f"❌ ALLOWED (bad): {name}")
    except SandboxError as error:
        print(f"✅ BLOCKED {name:13} | {error}")
for name, sql in GOOD.items():
    print(f"✅ ALLOWED {name:13} | {run(path, sql)}")

os.remove(path)
print("pwn files created:", [p for p in ("/tmp/pwn.php", "/tmp/pwn2.php") if os.path.exists(p)])