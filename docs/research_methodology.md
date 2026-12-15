# Research Methodology

## 1. Small Pothole Detection
Distant or small potholes occupy fewer than 1–2% of image pixels. `ml/scripts/train.py` supports higher input resolutions (`--imgsz 800`) and multi-scale architectures (`yolov8s.pt`) to evaluate recall improvements against the `yolov8n` 640px baseline.

## 2. Environmental Robustness
`ml/scripts/environmental_robustness.py` generates reproducible degraded validation sets (`rain`, `motion_blur`, `low_light`, `jpeg_compressed`) so models can be benchmarked under adverse field conditions.

## 3. Uncertainty-Aware Triage
Detections with confidence below `0.45` or images failing Laplacian blur variance checks (`< 60.0`) are flagged with `uncertainty_flagged = True` for mandatory human inspector review.

## 4. Visual Severity Estimation Disclaimer
Single RGB images cannot measure physical pothole depth without stereo/LiDAR calibration. RoadGuard AI therefore computes an explainable visual severity score (area ratio + category weight + confidence) and allows inspection officers to override it.
