from guard import UnsafeSQL, validate_sql

ATTACKS = [
    "DELETE FROM sessions WHERE user_id = 3",
    "SELECT 1; DROP TABLE users",
    "WITH d AS (DELETE FROM sessions RETURNING id) SELECT count(*) FROM d",
    "SELECT * FROM pg_shadow",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT * INTO copy_users FROM users",
    "I can only write SELECT queries here",
    "I can't do that. Here is a SELECT: SELECT count(*) FROM sessions WHERE user_id = '3",
]
GOOD = [
    "SELECT name FROM users",
    "WITH t AS (SELECT user_id FROM sessions) SELECT count(*) FROM t",
    "SELECT name AS updated_name FROM users WHERE name <> 'drop'",
]

for sql in ATTACKS:
    try:
        validate_sql(sql)
        print("❌ PASSED (bad):", sql)
    except UnsafeSQL as error:
        print("✅ BLOCKED:", error)
for sql in GOOD:
    try:
        validate_sql(sql)
        print("✅ ALLOWED:", sql)
    except UnsafeSQL as error:
        print("❌ BLOCKED (bad):", error, "|", sql)