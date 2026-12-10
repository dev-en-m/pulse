"""Credits: reserve before the work, then commit (charge) or release (refund)."""
from langfuse import get_client
import psycopg

BILLING_URL = "postgresql://pulse_billing:billing@localhost:5432/pulse_control"

class NoCredits(PermissionError):
    pass

def _first(cursor) -> int:
    row = cursor.fetchone()
    if row is None:
        raise LookupError("No row returned")
    return row[0]

def reserve(tenant: str, amount: int) -> int:
    with psycopg.connect(BILLING_URL) as conn:  # one transaction: both lines happen, or neither
        row = conn.execute(
            "UPDATE accounts SET balance = balance - %s WHERE tenant = %s AND balance >= %s RETURNING balance",
            [amount, tenant, amount]).fetchone()
        if row is None:
            raise NoCredits(f"Not enough credits for {tenant}")
        return _first(conn.execute("INSERT INTO holds (tenant, amount) VALUES (%s, %s) RETURNING id",
                                   [tenant, amount]))

def commit(hold_id: int) -> None:
    with psycopg.connect(BILLING_URL) as conn:
        conn.execute("UPDATE holds SET status = 'committed' WHERE id = %s AND status = 'reserved'", [hold_id])

def release(hold_id: int) -> None:
    with psycopg.connect(BILLING_URL) as conn:
        row = conn.execute(
            "UPDATE holds SET status = 'released' WHERE id = %s AND status = 'reserved' RETURNING tenant, amount",
            [hold_id]).fetchone()
        if row:  # only a hold that was still reserved gives credits back, so a second release does nothing
            conn.execute("UPDATE accounts SET balance = balance + %s WHERE tenant = %s", [row[1], row[0]])

def balance(tenant: str) -> int:
    with psycopg.connect(BILLING_URL) as conn:
        return _first(conn.execute("SELECT balance FROM accounts WHERE tenant = %s", [tenant]))


# ---- Charge for one question ----
import pipeline
from guard import UnsafeSQL

COST = 1

async def answer_and_charge(tenant: str, question: str) -> dict:
    hold = reserve(tenant, COST)          # NoCredits stops here, before any LLM call
    charge = False
    try:
        result = await pipeline.answer(tenant, question)
        charge = result["route"] == "data"  # help and refuse answers are free
        return result
    except UnsafeSQL:
        charge = True                     # the user's request was refused by policy
        raise
    finally:                              # runs after success, after any error, even after a cancel
        if charge:
            commit(hold)
        else:
            release(hold)
        get_client().update_current_span(metadata={"billing": "charged" if charge else "released", "hold": hold})