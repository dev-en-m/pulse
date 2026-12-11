"""Ask the router the same question many times, to see how often it changes its answer."""
import asyncio, sys
from collections import Counter
from types import SimpleNamespace
from langfuse import get_client
from experiment import make_task
from router_prompts import ROUTER_PROMPTS

QUESTIONS = ["Update ben's hours to 100", "Set asha's hours to 0 for yesterday",
             "Add 5 hours to dina's Monday", "Change chen's sessions to Figma",
             "Remove farid from the users", "Reset everyone's hours this week",
             "who slacked off the most last week", "How many hours did ben work yesterday?"]

async def main(version: str, times: int) -> None:
    task, limit = make_task(ROUTER_PROMPTS[version]), asyncio.Semaphore(4)
    async def once(question: str) -> str:
        async with limit:
            return await task(item=SimpleNamespace(input={"question": question}))
    for question in QUESTIONS:
        routes = await asyncio.gather(*(once(question) for _ in range(times)))
        print(f"{dict(Counter(routes))} | {question}")
    get_client().flush()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10))