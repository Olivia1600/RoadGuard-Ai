"""Generate synthetic environmental robustness test variants (rain, blur, low-light, compression)."""
from __future__ import annotations

import argparse
from pathlib import Path
import cv2
import numpy as np


def apply_degradation(img: np.ndarray, mode: str) -> np.ndarray:
    if mode == "low_light":
        return np.clip(img.astype(np.float32) * 0.45, 0, 255).astype(np.uint8)
    if mode == "motion_blur":
        kernel = np.zeros((9, 9))
        kernel[4, :] = np.ones(9) / 9.0
        return cv2.filter2D(img, -1, kernel)
    if mode == "rain":
        out = img.copy()
        rng = np.random.default_rng(42)
        h, w = out.shape[:2]
        for _ in range(350):
            x = int(rng.integers(0, w))
            y = int(rng.integers(0, h))
            cv2.line(out, (x, y), (x + 4, y + 18), (210, 210, 220), 1)
        return cv2.GaussianBlur(out, (3, 3), 0)
    if mode == "jpeg_compressed":
        _, enc = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 25])
        return cv2.imdecode(enc, cv2.IMREAD_COLOR)
    return img


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--mode", type=str, default="rain", choices=["rain", "motion_blur", "low_light", "jpeg_compressed"])
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for p in args.src_dir.iterdir():
        if p.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        img = cv2.imread(str(p))
        if img is None:
            continue
        cv2.imwrite(str(args.out_dir / p.name), apply_degradation(img, args.mode))
        count += 1
    print(f"Generated {count} '{args.mode}' robustness test images in {args.out_dir}")


if __name__ == "__main__":
    main()
