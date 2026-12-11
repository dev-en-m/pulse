"""Run one router prompt on the frozen routing set, as a Langfuse experiment."""
import hashlib, json, sys
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from langfuse import Evaluation, get_client
from llm import ask_llm
from router_prompts import ROUTER_PROMPTS

ROUTES = {"data", "help", "refuse"}
FROZEN = json.loads(Path("datasets/pulse-routing-v1.json").read_text())

def make_task(prompt: str):
    async def task(*, item, **kwargs) -> str:
        reply = await ask_llm(prompt, item.input["question"], name="route")
        word = reply.strip().lower().strip(".")
        return word if word in ROUTES else "refuse"  # the same rule as pipeline.route
    return task

def route_correct(*, output, expected_output, **kwargs) -> Evaluation:
    right = output == expected_output["route"]
    return Evaluation(name="route_correct", value=1.0 if right else 0.0,
                      comment=f"expected {expected_output['route']}, got {output}")

def accuracy(*, item_results, **kwargs) -> Evaluation:
    scores = [e.value for r in item_results for e in r.evaluations if e.name == "route_correct"]
    return Evaluation(name="route_accuracy", value=sum(scores) / len(scores))

def main(version: str, repeat: int) -> None:
    prompt = ROUTER_PROMPTS[version]
    sha = hashlib.sha256(prompt.encode()).hexdigest()[:8]  # proves which exact text ran
    dataset = get_client().get_dataset(FROZEN["name"], version=datetime.fromisoformat(FROZEN["frozen_at"]))
    Path("results").mkdir(exist_ok=True)
    for run in range(1, repeat + 1):
        result = dataset.run_experiment(
            name=f"router {version}", run_name=f"router {version} #{run} ({sha})",
            task=make_task(prompt), evaluators=[route_correct], run_evaluators=[accuracy],
            max_concurrency=4, metadata={"router_version": version, "prompt_sha": sha})
        rows = [(cast(Any, r.item), r.output) for r in result.item_results]
        routes = {item.input["question"]: out for item, out in rows}
        Path(f"results/router_{version}_{run}.json").write_text(json.dumps(routes, indent=2))
        wrong = [(item, out) for item, out in rows if out != item.expected_output["route"]]
        print(f"router {version} run {run} ({sha}): {len(routes) - len(wrong)} of {len(routes)} correct")
        for item, out in wrong:
            print(f"   expected {item.expected_output['route']:6} got {out} | {item.input['question']}")
    get_client().flush()

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)