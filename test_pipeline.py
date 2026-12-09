import asyncio
import pipeline

GOOD = ("SELECT u.name, SUM(EXTRACT(EPOCH FROM s.ended_at - s.started_at))/3600 AS hours "
        "FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.started_at >= now() - interval '7 days' "
        "GROUP BY u.id, u.name ORDER BY hours DESC LIMIT 1")
BAD = GOOD.replace("WHERE s.started_at >= now() - interval '7 days' ", "")  # no date range

CASES = {
    "happy":   ["data", GOOD, "Asha worked the most."],
    "retry":   ["data", BAD, GOOD],
    "help":    ["help"],
    "two bad": ["data", BAD, BAD],
}

async def main():
    for name, replies in CASES.items():
        queue = list(replies)
        async def fake_llm(system, user):  # returns the next planned reply
            return queue.pop(0)
        pipeline.ask_llm = fake_llm
        try:
            result = await pipeline.answer("acme", "Who worked the most?")
            print(f"{name:8} calls={result['calls']} | {result['answer'][:60]}")
        except Exception as error:
            print(f"{name:8} STOPPED {type(error).__name__}: {error}")

asyncio.run(main())