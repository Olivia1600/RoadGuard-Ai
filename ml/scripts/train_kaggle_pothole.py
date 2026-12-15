"""
Download Kaggle 'andrewmvd/pothole-detection', convert Pascal VOC XML to YOLO format,
train YOLOv8n pothole detector, evaluate, and export weights to ml/weights/pothole_kaggle_best.pt.
"""
from __future__ import annotations

import json
import random
import shutil
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import yaml


def convert_voc_pothole_xml(xml_path: Path) -> list[str]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    size = root.find("size")
    if size is None:
        return []
    w = float(size.findtext("width", "0"))
    h = float(size.findtext("height", "0"))
    if w <= 0 or h <= 0:
        return []

    lines: list[str] = []
    for obj in root.findall("object"):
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
        lines.append(f"0 {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")
    return lines


def prepare_kaggle_dataset(raw_root: Path, out_dir: Path, val_ratio: float = 0.2, seed: int = 42) -> Path:
    images = sorted(
        [p for p in raw_root.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    )
    xml_by_stem = {p.stem: p for p in raw_root.rglob("*.xml")}

    paired = [(img, xml_by_stem[img.stem]) for img in images if img.stem in xml_by_stem]
    if not paired:
        raise RuntimeError(f"No paired image + XML files found in {raw_root}")

    rng = random.Random(seed)
    rng.shuffle(paired)

    n_val = max(1, int(len(paired) * val_ratio))
    splits = {
        "val": paired[:n_val],
        "train": paired[n_val:],
    }

    if out_dir.exists():
        shutil.rmtree(out_dir)

    total_boxes = 0
    for split_name, items in splits.items():
        img_out = out_dir / "images" / split_name
        lbl_out = out_dir / "labels" / split_name
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)
        for img_path, xml_path in items:
            shutil.copy2(img_path, img_out / img_path.name)
            yolo_lines = convert_voc_pothole_xml(xml_path)
            total_boxes += len(yolo_lines)
            (lbl_out / f"{img_path.stem}.txt").write_text("\n".join(yolo_lines))

    yaml_path = out_dir / "dataset.yaml"
    yaml_cfg = {
        "path": str(out_dir.resolve()),
        "train": "images/train",
        "val": "images/val",
        "names": {0: "pothole"},
    }
    yaml_path.write_text(yaml.safe_dump(yaml_cfg, sort_keys=False))
    print(f"Prepared {len(splits['train'])} train and {len(splits['val'])} val images ({total_boxes} pothole boxes).")
    return yaml_path


def main() -> None:
    import kagglehub
    import torch
    from ultralytics import YOLO

    root_dir = Path(__file__).resolve().parents[2]
    dataset_dir = root_dir / "ml" / "datasets" / "pothole_kaggle"
    weights_dir = root_dir / "ml" / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    eval_out = root_dir / "ml" / "experiments" / "pothole_kaggle_eval.json"
    eval_out.parent.mkdir(parents=True, exist_ok=True)

    print("Downloading Kaggle dataset 'andrewmvd/pothole-detection'...")
    raw_path = Path(kagglehub.dataset_download("andrewmvd/pothole-detection"))
    print("Dataset downloaded to:", raw_path)

    yaml_path = prepare_kaggle_dataset(raw_path, dataset_dir)

    has_cuda = torch.cuda.is_available()
    device = "0" if has_cuda else "cpu"
    epochs = 25 if has_cuda else 15
    imgsz = 640 if has_cuda else 416
    batch = 16 if has_cuda else 8
    print(f"Training YOLOv8n on device={device} (epochs={epochs}, imgsz={imgsz}, batch={batch})...")

    model = YOLO("yolov8n.pt")
    model.train(
        data=str(yaml_path),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        patience=8,
        device=device,
        project=str(root_dir / "ml" / "experiments" / "runs"),
        name="pothole_kaggle",
        exist_ok=True,
        seed=42,
    )

    best_pt = root_dir / "ml" / "experiments" / "runs" / "pothole_kaggle" / "weights" / "best.pt"
    target_pt = weights_dir / "pothole_kaggle_best.pt"
    if best_pt.exists():
        shutil.copy2(best_pt, target_pt)
    else:
        last_pt = root_dir / "ml" / "experiments" / "runs" / "pothole_kaggle" / "weights" / "last.pt"
        shutil.copy2(last_pt, target_pt)

    # Evaluate best weights
    eval_model = YOLO(str(target_pt))
    t0 = time.perf_counter()
    metrics = eval_model.val(data=str(yaml_path), split="val", imgsz=imgsz, device=device)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    p = float(metrics.box.mp)
    r = float(metrics.box.mr)
    f1 = round((2 * p * r) / max(1e-9, p + r), 4)
    summary = {
        "dataset": "andrewmvd/pothole-detection",
        "weights_path": str(target_pt),
        "device": device,
        "epochs": epochs,
        "imgsz": imgsz,
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1_score": f1,
        "map50": round(float(metrics.box.map50), 4),
        "map50_95": round(float(metrics.box.map), 4),
        "inference_latency_ms": round(float(metrics.speed.get("inference", 0.0)), 2),
        "total_eval_time_ms": elapsed_ms,
    }
    eval_out.write_text(json.dumps(summary, indent=2))
    print("Evaluation summary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
