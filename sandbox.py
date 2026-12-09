"""Run untrusted report SQL on a SQLite file: read only, allowed actions only, time limit."""
import sqlite3, time

ALLOWED_TABLES = {"s"}
ALLOWED_FUNCTIONS = {"sum", "count", "avg", "min", "max", "round", "date", "strftime", "lower", "upper", "coalesce"}
TIME_LIMIT = 2.0  # seconds

class SandboxError(PermissionError):
    pass

def authorizer(action, arg1, arg2, db_name, trigger):
    """SQLite asks this function before each action. Anything not listed is denied."""
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1 in ALLOWED_TABLES and db_name in ("main", None):  # count run with db_name=None 
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and arg2 in ALLOWED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def rows(path: str, sql: str):
    """Yield result rows one at a time, with all three locks on."""
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)  # the file is read-only for this connection
    conn.set_authorizer(authorizer)
    deadline = time.monotonic() + TIME_LIMIT
    conn.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)  # True = stop the query
    try:
        yield from conn.execute(sql)
    except sqlite3.DatabaseError as error:
        raise SandboxError(str(error)) from None
    finally:
        conn.close()

def run(path: str, sql: str) -> list[tuple]:
    """For small results: all rows in a list."""
    return list(rows(path, sql))