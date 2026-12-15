"""Validate YOLO dataset structure, image integrity, and bounding box coordinates."""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image


def validate_dataset(dataset_dir: Path) -> bool:
    errors = []
    checked_images = 0

    for split in ("train", "val", "test"):
        img_dir = dataset_dir / "images" / split
        lbl_dir = dataset_dir / "labels" / split
        if not img_dir.exists():
            errors.append(f"Missing directory: {img_dir}")
            continue
        for img_path in img_dir.iterdir():
            if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            checked_images += 1
            try:
                with Image.open(img_path) as im:
                    im.verify()
            except Exception as exc:
                errors.append(f"Corrupt image {img_path}: {exc}")

            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            if lbl_path.exists():
                for idx, line in enumerate(lbl_path.read_text().splitlines(), start=1):
                    if not line.strip():
                        continue
                    parts = line.split()
                    if len(parts) != 5:
                        errors.append(f"{lbl_path}:{idx} expected 5 columns, got {len(parts)}")
                        continue
                    coords = [float(x) for x in parts[1:]]
                    if any(c < 0.0 or c > 1.0 for c in coords):
                        errors.append(f"{lbl_path}:{idx} normalized coords out of [0,1]: {coords}")

    print(f"Checked {checked_images} images. Errors: {len(errors)}")
    for err in errors[:20]:
        print(" -", err)
    return len(errors) == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=Path("ml/datasets/processed"))
    args = parser.parse_args()
    ok = validate_dataset(args.dataset_dir)
    raise SystemExit(0 if ok else 1)
