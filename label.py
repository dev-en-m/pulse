"""Label the real questions by hand. Pulse's own route stays hidden, so it cannot steer you."""
import json
from pathlib import Path
from langfuse import get_client

LABELS = Path("labels.json")
KEYS = {"d": "data", "h": "help", "r": "refuse"}

def as_dict(value) -> dict:
    """Langfuse sends input and output as raw JSON text. Make it a dict again."""
    if isinstance(value, dict):
        return value
    try:
        return json.loads(value) if value else {}
    except json.JSONDecodeError:
        return {}

def traffic_questions() -> dict[str, dict]:
    """Every root ask_data span from the traffic script, newest first, one per question."""
    langfuse, cursor, found = get_client(), None, {}
    while True:
        page = langfuse.api.observations.get_many(
            name="ask_data", user_id="traffic-script", is_root_observation=True,
            fields="core,basic,io", limit=100, cursor=cursor)
        for obs in page.data:
            question = as_dict(obs.input).get("question")
            if question and question not in found:
                found[question] = {"trace_id": obs.trace_id, "pulse_route": as_dict(obs.output).get("route")}
        cursor = page.meta.cursor
        if not cursor:
            return found

def main() -> None:
    labels = json.loads(LABELS.read_text()) if LABELS.exists() else []
    done = {item["question"] for item in labels}
    for question, trace in traffic_questions().items():
        if question in done:
            continue  # you can stop with Ctrl+C and continue later
        answer = ""
        while answer not in KEYS:
            answer = input(f"\n{question}\n  correct route? [d]ata [h]elp [r]efuse: ").strip().lower()
        labels.append({"question": question, "expected_route": KEYS[answer], **trace})
        LABELS.write_text(json.dumps(labels, indent=2))
    agree = sum(item["expected_route"] == item["pulse_route"] for item in labels)
    print(f"\n{len(labels)} questions labelled. Pulse agreed with you on {agree}.")
    for item in labels:
        if item["expected_route"] != item["pulse_route"]:
            print(f"  you: {item['expected_route']:6} | Pulse: {item['pulse_route']} | {item['question']}")

if __name__ == "__main__":
    main()