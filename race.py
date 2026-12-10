"""20 requests at the same moment. Acme has 1 credit. How many get through?"""
import sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import psycopg
import billing

URL = billing.BILLING_URL
THREADS = 20

def naive_reserve(tenant: str, amount: int) -> int:
    """Read the balance, check it in Python, then write the new balance."""
    with psycopg.connect(URL) as conn:
        balance = billing._first(conn.execute("SELECT balance FROM accounts WHERE tenant = %s", [tenant]))
        if balance < amount:
            raise billing.NoCredits(f"Not enough credits for {tenant}")
        time.sleep(0.05)  # a small, normal delay: network, a log line, a busy server
        conn.execute("UPDATE accounts SET balance = %s WHERE tenant = %s", [balance - amount, tenant])
        return billing._first(conn.execute("INSERT INTO holds (tenant, amount) VALUES (%s, %s) RETURNING id",
                                           [tenant, amount]))

def locked_reserve(tenant: str, amount: int) -> int:
    """The same read-check-write, but FOR UPDATE locks the row until this transaction ends."""
    with psycopg.connect(URL) as conn:
        balance = billing._first(conn.execute("SELECT balance FROM accounts WHERE tenant = %s FOR UPDATE", [tenant]))
        if balance < amount:
            raise billing.NoCredits(f"Not enough credits for {tenant}")
        time.sleep(0.05)
        conn.execute("UPDATE accounts SET balance = %s WHERE tenant = %s", [balance - amount, tenant])
        return billing._first(conn.execute("INSERT INTO holds (tenant, amount) VALUES (%s, %s) RETURNING id",
                                           [tenant, amount]))

def run(reserve_fn) -> None:
    with psycopg.connect(URL) as conn:
        saved = billing.balance("acme")
        last_hold = billing._first(conn.execute("SELECT coalesce(max(id), 0) FROM holds"))
        conn.execute("UPDATE accounts SET balance = 1 WHERE tenant = 'acme'")
    start = threading.Barrier(THREADS)   # all threads wait here, then start together

    def one_request(_):
        start.wait()
        try:
            reserve_fn("acme", 1)
            return "allowed"
        except billing.NoCredits:
            return "refused"

    with ThreadPoolExecutor(THREADS) as pool:
        results = list(pool.map(one_request, range(THREADS)))
    print(f"{reserve_fn.__name__:14} allowed {results.count('allowed'):2} | "
          f"refused {results.count('refused'):2} | balance after: {billing.balance('acme')}")
    with psycopg.connect(URL) as conn:  # clean up: close this run's holds, restore the real balance
        conn.execute("UPDATE holds SET status = 'released' WHERE id > %s", [last_hold])
        conn.execute("UPDATE accounts SET balance = %s WHERE tenant = 'acme'", [saved])

if __name__ == "__main__":
    versions = {"naive": naive_reserve, "locked": locked_reserve, "atomic": billing.reserve}
    run(versions[sys.argv[1]])