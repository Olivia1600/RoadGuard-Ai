"""CLI prediction script for images or videos using trained RoadGuard AI weights."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=str, required=True)
    parser.add_argument("--source", type=str, required=True)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--save-dir", type=str, default="ml/experiments/predictions")
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.weights)
    model.predict(source=args.source, conf=args.conf, save=True, project=args.save_dir)
    print(f"Predictions saved under {Path(args.save_dir)}")


if __name__ == "__main__":
    main()
