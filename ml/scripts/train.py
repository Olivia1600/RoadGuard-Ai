"""Train Ultralytics YOLO road damage detector with reproducible configuration."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train RoadGuard AI YOLO model.")
    parser.add_argument("--data", type=str, default="ml/configs/rdd2022.yaml")
    parser.add_argument("--model", type=str, default="yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--lr0", type=float, default=0.01)
    parser.add_argument("--patience", type=int, default=15)
    parser.add_argument("--device", type=str, default="0")
    parser.add_argument("--project", type=str, default="ml/experiments/runs")
    parser.add_argument("--name", type=str, default="roadguard_baseline")
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.model)
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        lr0=args.lr0,
        patience=args.patience,
        device=args.device,
        project=args.project,
        name=args.name,
        seed=42,
        deterministic=True,
    )
    print("Training completed. Best weights saved under:", Path(args.project) / args.name / "weights" / "best.pt")
    return results


if __name__ == "__main__":
    main()
