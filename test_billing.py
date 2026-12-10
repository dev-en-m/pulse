from contextlib import contextmanager

import pytest

import billing


class FakeConn:
    def __init__(self, rows):
        self.rows = list(rows)

    def execute(self, sql, params=None):
        return self

    def fetchone(self):
        return self.rows.pop(0)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def conn(monkeypatch):
    def install(*rows):
        fake = FakeConn(rows)
        monkeypatch.setattr(billing.psycopg, "connect", lambda url: fake)
        return fake

    return install


def test_reserve_returns_hold_id(conn):
    conn((90,), (7,))
    assert billing.reserve("acme", 10) == 7


def test_reserve_without_credits(conn):
    conn(None)
    with pytest.raises(billing.NoCredits):
        billing.reserve("acme", 10)


def test_balance_returns_value(conn):
    conn((42,))
    assert billing.balance("acme") == 42


def test_balance_unknown_tenant(conn):
    conn(None)
    with pytest.raises(LookupError):
        billing.balance("nobody")
