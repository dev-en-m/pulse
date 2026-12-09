"""Create one database per tenant and fill it with fake activity."""
import random
from datetime import datetime, timedelta, timezone
import psycopg
from psycopg import sql

ADMIN = "postgresql://postgres:pulse@localhost:5432/postgres"
TENANTS = {
    "acme":   ["asha", "ben", "chen", "dina"],
    "globex": ["eve", "farid", "gita"],
}
APPS = [("VS Code", True), ("Slack", True), ("Figma", True), ("YouTube", False)]

SCHEMA = """
CREATE TABLE users (id serial PRIMARY KEY, name text NOT NULL);
CREATE TABLE apps (id serial PRIMARY KEY, name text NOT NULL, productive boolean NOT NULL);
CREATE TABLE sessions (
  id serial PRIMARY KEY,
  user_id int NOT NULL REFERENCES users(id),
  app_id int NOT NULL REFERENCES apps(id),
  started_at timestamptz NOT NULL,
  ended_at timestamptz NOT NULL
);
"""

random.seed(42)
with psycopg.connect(ADMIN, autocommit=True) as admin:
    for tenant in TENANTS:
        name = sql.Identifier(tenant)
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(name))
        admin.execute(sql.SQL("CREATE DATABASE {}").format(name))

now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
for tenant, people in TENANTS.items():
    with psycopg.connect(f"postgresql://postgres:pulse@localhost:5432/{tenant}") as conn:
        conn.execute(SCHEMA)
        for name in people:
            conn.execute("INSERT INTO users (name) VALUES (%s)", [name])
        for name, productive in APPS:
            conn.execute("INSERT INTO apps (name, productive) VALUES (%s, %s)", [name, productive])
        for user_id in range(1, len(people) + 1):
            for day in range(14):  # two weeks of work
                start = now - timedelta(days=day, hours=random.randint(1, 6))
                for _ in range(4):  # four sessions a day
                    length = timedelta(minutes=random.randint(30, 150))
                    conn.execute(
                        "INSERT INTO sessions (user_id, app_id, started_at, ended_at)"
                        " VALUES (%s, %s, %s, %s)",
                        [user_id, random.randint(1, len(APPS)), start, start + length],
                    )
                    start += length
        print(f"{tenant}: {len(people)} users seeded")