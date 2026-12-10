from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.training_data import load_canonical_samples, validate_dataset_splits


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate canonical drawing training data and split isolation.")
    parser.add_argument("canonical_dirs", nargs="+", type=Path)
    args = parser.parse_args()
    samples = [sample for directory in args.canonical_dirs for sample in load_canonical_samples(directory)]
    errors = validate_dataset_splits(samples)
    if errors:
        raise SystemExit("\n".join(errors))
    annotation_count = sum(len(sample["annotations"]) for sample in samples)
    print(f"Validated {len(samples)} images and {annotation_count} annotations; no split leakage found.")


if __name__ == "__main__":
    main()
