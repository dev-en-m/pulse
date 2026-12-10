"""Grade each answer by hand: pass or fail. You see what the judge will see, and nothing more."""
import json
from pathlib import Path

ANSWERS, GRADES = Path("answers.json"), Path("human_grades.json")

def main() -> None:
    items = json.loads(ANSWERS.read_text())
    grades = json.loads(GRADES.read_text()) if GRADES.exists() else {}
    for item in items:
        key = str(item["id"])
        if key in grades:
            continue  # Ctrl+C is safe: the next run continues here
        print(f"\n#{item['id']}  {item['question']}\nSQL: {item['sql']}\nResult: {item['result']}\nAnswer: {item['answer']}")
        grade = ""
        while grade not in ("p", "f"):
            grade = input("  [p]ass or [f]ail? ").strip().lower()
        grades[key] = "pass" if grade == "p" else "fail"
        GRADES.write_text(json.dumps(grades, indent=2))
    changed = [item for item in items if item["source"] != "real"]
    caught = sum(grades[str(item["id"])] == "fail" for item in changed)
    values = list(grades.values())
    print(f"\n{len(values)} graded: {values.count('pass')} pass, {values.count('fail')} fail.")
    print(f"You failed {caught} of the {len(changed)} changed copies.")

if __name__ == "__main__":
    main()