"""Run the LLM judge on every answer, then measure how often it agrees with your grades."""
import asyncio, json, sys
from pathlib import Path
from llm import ask_llm

JUDGES = {
    "v1": "You grade answers from a data assistant. Is this a good answer? Reply with one word: PASS or FAIL.",
    "v2": """You grade one answer from a data assistant for a team manager.
Grade the answer against the Result. Do not grade the SQL: assume the Result is correct.
The answer passes only if all 4 checks pass:
1. Correct: every number and name in the answer is in the Result (rounding and thousands commas are fine).
2. Grounded: the answer claims nothing that the Result does not show. No reasons, causes or guesses.
3. On topic: it answers the Question that was asked. If the Result is empty or null, saying there is no data is correct.
4. Short: 1 or 2 sentences. It does not describe the SQL or the method.
Small style problems, such as "2001.0 people", do not fail an answer.
Reply with exactly 2 lines:
REASON: <the check that failed and why, or "all checks pass">
VERDICT: PASS or FAIL""",
}

def verdict(reply: str) -> str:
    """The last line decides. Anything that is not clearly PASS is a fail."""
    last = reply.strip().splitlines()[-1].upper() if reply.strip() else ""
    return "pass" if "PASS" in last and "FAIL" not in last else "fail"

async def grade(item: dict, prompt: str, limit: asyncio.Semaphore) -> tuple[str, str]:
    case = f"Question: {item['question']}\nSQL: {item['sql']}\nResult: {item['result']}\nAnswer: {item['answer']}"
    async with limit:
        reply = await ask_llm(prompt, case, name="judge")
    return verdict(reply), reply.strip().splitlines()[0] if reply.strip() else ""

async def main(version: str) -> None:
    items = json.loads(Path("answers.json").read_text())
    human = json.loads(Path("human_grades.json").read_text())
    limit = asyncio.Semaphore(4)
    judged = await asyncio.gather(*(grade(item, JUDGES[version], limit) for item in items))
    rows = [(item, human[str(item["id"])], judge, why) for item, (judge, why) in zip(items, judged)]
    Path(f"judge_{version}.json").write_text(json.dumps(
        [{"id": i["id"], "human": h, "judge": j, "reason": w} for i, h, j, w in rows], indent=2))
    agree = sum(h == j for _, h, j, _ in rows)
    false_pass = [(i, w) for i, h, j, w in rows if h == "fail" and j == "pass"]
    false_fail = [(i, w) for i, h, j, w in rows if h == "pass" and j == "fail"]
    print(f"judge {version}: agrees with you on {agree} of {len(rows)} ({agree / len(rows):.0%})")
    print(f"  false pass (you fail, judge pass): {len(false_pass)}   <- the dangerous kind")
    print(f"  false fail (you pass, judge fail): {len(false_fail)}")
    for item, why in false_pass + false_fail:
        print(f"  #{item['id']:<3} {item['source']:24} | {item['answer']}\n       judge: {why}")

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "v1"))