from __future__ import annotations

import argparse
import json
from pathlib import Path


def choose(first: dict, second: dict) -> tuple[dict, str]:
    candidates = [first, second]
    f1_gap = abs(float(first["end_to_end_f1"]) - float(second["end_to_end_f1"]))
    if f1_gap >= 0.01:
        return max(candidates, key=lambda item: float(item["end_to_end_f1"])), "端到端 F1 差距至少 1 个百分点"
    oriented = lambda item: min(float(item["rotated_recall"]), float(item["vertical_recall"]))
    oriented_gap = abs(oriented(first) - oriented(second))
    if oriented_gap > 0:
        return max(candidates, key=oriented), "F1 接近，斜排和竖排的较低召回率更高"
    return min(candidates, key=lambda item: float(item["cpu_ms"])), "F1 与方向召回相同，CPU 推理更快"


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the detector selection policy to two evaluation JSON files.")
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    first = json.loads(args.first.read_text(encoding="utf-8"))
    second = json.loads(args.second.read_text(encoding="utf-8"))
    winner, reason = choose(first, second)
    print(json.dumps({"winner": winner.get("model"), "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    main()
