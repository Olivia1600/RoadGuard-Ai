"""
Prepare RDD2022 (Pascal VOC XML or YOLO txt) into clean, leakage-free train/val/test YOLO splits.
Reference dataset: https://github.com/sekilab/RoadDamageDetector
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

CLASS_MAP: Dict[str, int] = {
    "D00": 0,  # longitudinal_crack
    "D10": 1,  # transverse_crack
    "D20": 2,  # alligator_crack
    "D40": 3,  # pothole
}


def convert_voc_xml_to_yolo(xml_path: Path) -> List[str]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    size = root.find("size")
    if size is None:
        return []
    w = float(size.findtext("width", "0"))
    h = float(size.findtext("height", "0"))
    if w <= 0 or h <= 0:
        return []

    lines: List[str] = []
    for obj in root.findall("object"):
        name = (obj.findtext("name") or "").strip()
        if name not in CLASS_MAP:
            continue
        cls_id = CLASS_MAP[name]
        bnd = obj.find("bndbox")
        if bnd is None:
            continue
        xmin = max(0.0, float(bnd.findtext("xmin", "0")))
        ymin = max(0.0, float(bnd.findtext("ymin", "0")))
        xmax = min(w, float(bnd.findtext("xmax", "0")))
        ymax = min(h, float(bnd.findtext("ymax", "0")))
        if xmax <= xmin or ymax <= ymin:
            continue
        xc = ((xmin + xmax) / 2.0) / w
        yc = ((ymin + ymax) / 2.0) / h
        bw = (xmax - xmin) / w
        bh = (ymax - ymin) / h
        lines.append(f"{cls_id} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")
    return lines


def prepare_splits(
    raw_dir: Path,
    out_dir: Path,
    train_ratio: float = 0.75,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> Dict:
    images = sorted(
        [p for p in raw_dir.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    )
    if not images:
        raise FileNotFoundError(
            f"No images found in {raw_dir}. Download RDD2022 from https://github.com/sekilab/RoadDamageDetector first."
        )

    rng = random.Random(seed)
    rng.shuffle(images)

    n = len(images)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)
    splits: List[Tuple[str, List[Path]]] = [
        ("train", images[:n_train]),
        ("val", images[n_train : n_train + n_val]),
        ("test", images[n_train + n_val :]),
    ]

    class_counts: Counter = Counter()
    split_counts: Dict[str, int] = {}

    for split_name, split_imgs in splits:
        img_out = out_dir / "images" / split_name
        lbl_out = out_dir / "labels" / split_name
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)
        split_counts[split_name] = len(split_imgs)

        for img_path in split_imgs:
            shutil.copy2(img_path, img_out / img_path.name)
            xml_candidate = img_path.with_suffix(".xml")
            txt_candidate = img_path.with_suffix(".txt")
            yolo_lines: List[str] = []

            if xml_candidate.exists():
                yolo_lines = convert_voc_xml_to_yolo(xml_candidate)
            elif txt_candidate.exists():
                yolo_lines = [ln.strip() for ln in txt_candidate.read_text().splitlines() if ln.strip()]

            for ln in yolo_lines:
                cls_id = int(ln.split()[0])
                class_counts[str(cls_id)] += 1

            (lbl_out / f"{img_path.stem}.txt").write_text("\n".join(yolo_lines))

    stats = {
        "total_images": n,
        "splits": split_counts,
        "class_distribution": dict(class_counts),
        "seed": seed,
    }
    (out_dir / "dataset_stats.json").write_text(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare RDD2022 dataset for YOLO training.")
    parser.add_argument("--raw-dir", type=Path, default=Path("ml/datasets/raw"))
    parser.add_argument("--out-dir", type=Path, default=Path("ml/datasets/processed"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = prepare_splits(args.raw_dir, args.out_dir, seed=args.seed)
    print(json.dumps(result, indent=2))
