from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.training_data import export_training_artifacts, import_cvat_xml, validate_dataset_splits, write_canonical_samples


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert reviewed CVAT dimension callouts into training datasets.")
    parser.add_argument("--cvat-xml", type=Path, required=True)
    parser.add_argument("--images-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--split", choices=("train", "validation", "test"), required=True)
    parser.add_argument("--source-family", required=True)
    args = parser.parse_args()

    samples = import_cvat_xml(
        args.cvat_xml,
        args.images_dir,
        dataset=args.dataset,
        split=args.split,
        default_source_family=args.source_family,
    )
    errors = validate_dataset_splits(samples)
    if errors:
        raise SystemExit("\n".join(errors))
    canonical_dir = args.output_dir / "canonical"
    write_canonical_samples(samples, canonical_dir)
    outputs = export_training_artifacts(samples, args.output_dir)
    print(f"Converted {len(samples)} images into {args.output_dir}")
    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
