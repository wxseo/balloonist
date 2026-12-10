from __future__ import annotations

import json
from pathlib import Path
from time import time

from app.config import DATA_DIR
from app.models import InspectionItemV2


TRAINING_FEEDBACK_DIR = DATA_DIR / "training-feedback"


def append_training_feedback(
    job_id: str,
    user_id: str | None,
    before: list[InspectionItemV2],
    after: list[InspectionItemV2],
    *,
    output_dir: Path = TRAINING_FEEDBACK_DIR,
) -> Path | None:
    before_by_id = {item.id: item for item in before}
    changes = []
    for item in after:
        previous = before_by_id.get(item.id)
        if previous is not None and previous.model_dump(mode="json") == item.model_dump(mode="json"):
            continue
        changes.append(
            {
                "item_id": item.id,
                "before": previous.model_dump(mode="json") if previous else None,
                "after": item.model_dump(mode="json"),
            }
        )
    after_ids = {item.id for item in after}
    for previous in before:
        if previous.id not in after_ids:
            changes.append({"item_id": previous.id, "before": previous.model_dump(mode="json"), "after": None})
    if not changes:
        return None
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{job_id}.jsonl"
    event = {
        "schema_version": "2.0",
        "job_id": job_id,
        "user_id": user_id,
        "created_at": time(),
        "changes": changes,
    }
    with path.open("a", encoding="utf-8") as destination:
        destination.write(json.dumps(event, ensure_ascii=False) + "\n")
    return path
