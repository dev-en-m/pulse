"""Shared test setup. Every test starts with known credits, and the old balances come back after it."""
import psycopg, pytest
import billing

@pytest.fixture(autouse=True)
def known_credits():
    with psycopg.connect(billing.BILLING_URL) as conn:
        saved = conn.execute("SELECT tenant, balance FROM accounts").fetchall()
        conn.execute("UPDATE accounts SET balance = 100")
    yield                                    # the test runs here
    with psycopg.connect(billing.BILLING_URL) as conn:
        for tenant, balance in saved:        # put the real balances back, even after a failed test
            conn.execute("UPDATE accounts SET balance = %s WHERE tenant = %s", [balance, tenant])