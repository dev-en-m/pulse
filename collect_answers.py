"""Given: get the data answers from the C17 traces, and add some broken copies, so the judge has real work."""
import json, random, re
from pathlib import Path
from langfuse import get_client

def as_value(raw):
    """Langfuse sends input and output as raw JSON text. Turn it back into Python values."""
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw

def answer_call(trace_id: str) -> dict | None:
    """The LLM call that wrote the answer: its prompt has the question, SQL and result."""
    page = get_client().api.observations.get_many(trace_id=trace_id, type="GENERATION", fields="core,basic,io", limit=50)
    for obs in page.data:
        if (obs.name or "").endswith(": answer"):
            payload = as_value(obs.input)
            user = payload.get("user", "") if isinstance(payload, dict) else ""
            head, _, result = user.partition("\nResult: ")
            question, _, sql = head.removeprefix("Question: ").partition("\nSQL: ")
            return {"question": question, "sql": sql, "result": result, "answer": str(as_value(obs.output)).strip()}
    return None  # no answer call: the template wrote the answer, nothing for a judge to grade

def break_it(item: dict, rng: random.Random) -> dict:
    """A copy with one realistic mistake: a wrong number, or a claim that the result does not show."""
    number = re.search(r"\d+(\.\d+)?", item["answer"])
    if number and rng.random() < 0.6:
        wrong = round(float(number.group()) * 1.4 + 3, 1)
        text, kind = item["answer"][:number.start()] + f"{wrong:g}" + item["answer"][number.end():], "wrong number"
    else:
        text, kind = item["answer"].rstrip(".") + ", mostly because of long meetings.", "made-up reason"
    return {**item, "answer": text, "source": f"changed: {kind}"}

def main() -> None:
    labels = json.loads(Path("labels.json").read_text())
    real = []
    for label in labels:
        if label["expected_route"] == "data":
            found = answer_call(label["trace_id"])
            if found:
                real.append({**found, "trace_id": label["trace_id"], "source": "real"})
    rng = random.Random(7)
    broken = [break_it(item, rng) for item in rng.sample(real, k=min(8, len(real)))]
    items = real + broken
    rng.shuffle(items)
    for number, item in enumerate(items, start=1):
        item["id"] = number
    Path("answers.json").write_text(json.dumps(items, indent=2))
    print(f"{len(real)} real answers + {len(broken)} changed copies = {len(items)} in answers.json")

if __name__ == "__main__":
    main()