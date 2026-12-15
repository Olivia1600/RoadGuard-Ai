"""Evaluate trained YOLO road damage weights and export JSON metrics for RoadGuard Research."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate RoadGuard AI model.")
    parser.add_argument("--weights", type=str, required=True)
    parser.add_argument("--data", type=str, default="ml/configs/rdd2022.yaml")
    parser.add_argument("--split", type=str, default="val")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--out", type=Path, default=Path("ml/experiments/eval_metrics.json"))
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.weights)
    t0 = time.perf_counter()
    metrics = model.val(data=args.data, split=args.split, imgsz=args.imgsz)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    p = float(metrics.box.mp)
    r = float(metrics.box.mr)
    f1 = round((2 * p * r) / max(1e-9, p + r), 4)

    summary = {
        "weights": args.weights,
        "split": args.split,
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1_score": f1,
        "map50": round(float(metrics.box.map50), 4),
        "map50_95": round(float(metrics.box.map), 4),
        "total_eval_time_ms": elapsed_ms,
        "speed_ms_per_image": round(float(metrics.speed.get("inference", 0.0)), 2),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
