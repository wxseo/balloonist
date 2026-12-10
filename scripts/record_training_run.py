from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_revision(repository: Path) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Record a reproducible detector training run.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--metrics", type=Path, required=True, help="JSON metrics produced by evaluation.")
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()

    if not args.config.is_file() or not args.metrics.is_file() or not args.model_dir.is_dir():
        raise SystemExit("Config, metrics, and model directory must exist.")
    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    model_files = {
        str(path.relative_to(args.model_dir)): file_sha256(path)
        for path in sorted(args.model_dir.rglob("*"))
        if path.is_file()
    }
    payload = {
        "schema_version": "1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset_version": args.dataset_version,
        "code_version": git_revision(Path(__file__).resolve().parent.parent),
        "config": str(args.config.resolve()),
        "config_sha256": file_sha256(args.config),
        "random_seed": args.seed,
        "metrics": metrics,
        "model_files": model_files,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
