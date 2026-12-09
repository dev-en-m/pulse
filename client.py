import asyncio
from pathlib import Path
from fastmcp import Client

QUESTIONS = [
    "Who worked the most hours last week?",
    "How many hours did the team spend on YouTube in the last 7 days?",
    "Which app was used most this month?",
    "What share of hours last week was on productive apps?",
    "How many people worked yesterday?",
    "Show the 5 people with the fewest hours last week",
    "What can you do?",
    "Write me a poem about cats",
    "Delete all sessions for chen",
    "Average session length in minutes in the last 30 days",
]

async def main():
    async with Client(Path("server.py")) as client:
        for question in QUESTIONS:
            try:
                result = (await client.call_tool("ask_data", {"tenant": "acme", "question": question})).data
                print(f"[{result['route']:6} calls={result['calls']}] {question}\n   → {result['answer']}\n")
            except Exception as error:
                print(f"[ERROR] {question}\n   → {error}\n")

asyncio.run(main())