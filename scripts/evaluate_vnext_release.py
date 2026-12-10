from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.release_gates import evaluate_category_gate, evaluate_spatial_gate


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate frozen vNext category and spatial release gates.")
    parser.add_argument("metrics", type=Path, help="JSON file with categories and optional spatial metrics")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.metrics.read_text(encoding="utf-8"))
    report = {
        "categories": {
            category: evaluate_category_gate(category, metrics)
            for category, metrics in (payload.get("categories") or {}).items()
        },
        "spatial": evaluate_spatial_gate(payload.get("spatial") or {}),
    }
    report["auto_pass_categories"] = [
        category for category, result in report["categories"].items() if result["passed"]
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
