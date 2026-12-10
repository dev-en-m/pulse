"""Save the labels as a Langfuse dataset, then freeze it: record the exact time of this version."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
from langfuse import get_client
from langfuse.api import NotFoundError

NAME = "pulse-routing-v1"

def main() -> None:
    langfuse = get_client()
    labels = json.loads(Path("labels.json").read_text())
    try:
        langfuse.get_dataset(NAME)
        sys.exit(f"{NAME} already exists. A frozen set never changes: make {NAME[:-1]}2 instead.")
    except NotFoundError:
        pass
    langfuse.create_dataset(name=NAME, description="Routing questions from real traffic, labelled by hand.")
    for item in labels:
        langfuse.create_dataset_item(
            dataset_name=NAME,
            input={"question": item["question"]},
            expected_output={"route": item["expected_route"]},
            metadata={"pulse_route_when_labelled": item["pulse_route"]},
            source_trace_id=item["trace_id"],   # link back to the real trace
        )
    frozen_at = datetime.now(timezone.utc)
    Path("datasets").mkdir(exist_ok=True)
    Path(f"datasets/{NAME}.json").write_text(json.dumps(
        {"name": NAME, "frozen_at": frozen_at.isoformat(), "items": labels}, indent=2))
    check = langfuse.get_dataset(NAME, version=frozen_at)
    print(f"{NAME}: {len(check.items)} items, frozen at {frozen_at.isoformat()}")

if __name__ == "__main__":
    main()