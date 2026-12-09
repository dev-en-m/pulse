import asyncio
from pipeline import CallBudget, route

QUESTIONS = [
    "Who worked the most hours last week?",
    "What can you do?",
    "Write me a poem about cats",
]

async def main():
    for question in QUESTIONS:
        budget = CallBudget()
        print(f"{await route(budget, question):7} | calls: {budget.used} | {question}")
        print(f"Budget limit: {budget.limit}")
asyncio.run(main())