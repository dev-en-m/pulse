import psycopg

DB_URL = "postgresql://postgres:pulse@localhost:5432/{tenant}"

COLUMNS_SQL = """
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position
"""

FOREIGN_KEYS_SQL = """
SELECT conrelid::regclass, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE contype = 'f' AND connamespace = 'public'::regnamespace
"""

def get_schema(tenant: str) -> str:
    with psycopg.connect(DB_URL.format(tenant=tenant)) as conn:
        columns = conn.execute(COLUMNS_SQL).fetchall()
        foreign_keys = conn.execute(FOREIGN_KEYS_SQL).fetchall()
    tables: dict[str, list[str]] = {}
    for table, column, data_type in columns:
        tables.setdefault(table, []).append(f"{column} {data_type}")
    lines = [f"TABLE {t} ({', '.join(cols)})" for t, cols in tables.items()]
    lines += [f"FOREIGN KEY {table}: {rule}" for table, rule in foreign_keys]
    return "\n".join(lines)

if __name__ == "__main__":
    print(get_schema("acme"))