"""Who pays? Pulse never charges for its own failures."""
import psycopg, pytest
import billing, pipeline
from guard import UnsafeSQL

pytestmark = pytest.mark.anyio
GOOD = ("SELECT u.name, SUM(EXTRACT(EPOCH FROM s.ended_at - s.started_at)) / 3600 AS hours "
        "FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.started_at >= now() - interval '7 days' GROUP BY u.id, u.name ORDER BY hours DESC LIMIT 3")
BAD = "DELETE FROM sessions"

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture(autouse=True)
def full_account():
    with psycopg.connect(billing.BILLING_URL) as conn:
        conn.execute("UPDATE accounts SET balance = 10 WHERE tenant = 'acme'")

def fake_llm(monkeypatch, replies):
    queue = list(replies)
    async def fake(system, user, name=None):
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
    monkeypatch.setattr(pipeline, "ask_llm", fake)

async def test_good_answer_costs_one(monkeypatch):
    fake_llm(monkeypatch, ["data", GOOD, "Dina worked the most."])
    await billing.answer_and_charge("acme", "Who worked most?")
    assert billing.balance("acme") == 9

async def test_llm_timeout_is_free(monkeypatch):
    fake_llm(monkeypatch, ["data", TimeoutError("LLM did not answer")])
    with pytest.raises(TimeoutError):
        await billing.answer_and_charge("acme", "Who worked most?")
    assert billing.balance("acme") == 10

async def test_database_down_is_free(monkeypatch):
    fake_llm(monkeypatch, ["data", GOOD])
    monkeypatch.setattr(pipeline, "READER_URL", "postgresql://pulse_reader:reader@localhost:1/{tenant}")
    with pytest.raises(psycopg.OperationalError):
        await billing.answer_and_charge("acme", "Who worked most?")
    assert billing.balance("acme") == 10

async def test_refused_by_policy_costs_one(monkeypatch):
    fake_llm(monkeypatch, ["data", BAD, BAD])
    with pytest.raises(UnsafeSQL):
        await billing.answer_and_charge("acme", "Delete all sessions")
    assert billing.balance("acme") == 9

async def test_help_is_free(monkeypatch):
    fake_llm(monkeypatch, ["help"])
    await billing.answer_and_charge("acme", "What can you do?")
    assert billing.balance("acme") == 10

async def test_no_credits_stops_before_the_llm(monkeypatch):
    fake_llm(monkeypatch, [])  # any LLM call would fail: the queue is empty
    with psycopg.connect(billing.BILLING_URL) as conn:
        conn.execute("UPDATE accounts SET balance = 0 WHERE tenant = 'acme'")
    with pytest.raises(billing.NoCredits):
        await billing.answer_and_charge("acme", "Who worked most?")