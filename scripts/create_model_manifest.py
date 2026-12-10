from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a verified runtime manifest for an exported detector.")
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--file", action="append", default=[], help="Relative model file to hash; repeat as needed.")
    args = parser.parse_args()
    files = {}
    for relative in args.file:
        path = args.model_dir / relative
        if not path.is_file():
            raise SystemExit(f"Missing model file: {path}")
        files[relative] = file_sha256(path)
    payload = {
        "schema_version": "1.0",
        "model_name": args.model_name,
        "model_version": args.model_version,
        "dataset_version": args.dataset_version,
        "classes": ["dimension_callout"],
        "files": files,
    }
    target = args.model_dir / "model_manifest.json"
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
