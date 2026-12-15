# Model Training & Inference Setup

RoadGuard AI uses Ultralytics YOLO trained on the **RDD2022** Road Damage Dataset (`D00` Longitudinal Crack, `D10` Transverse Crack, `D20` Alligator Crack, `D40` Pothole).

## 1. Install ML Dependencies
```bash
cd ml
pip install -r requirements.txt
```

## 2. Prepare & Validate Dataset
Download RDD2022 into `ml/datasets/raw/`, then run:
```bash
python ml/scripts/prepare_dataset.py --raw-dir ml/datasets/raw --out-dir ml/datasets/processed
python ml/scripts/validate_dataset.py --dataset-dir ml/datasets/processed
```

## 3. Train Baseline or Improved Model
```bash
python ml/scripts/train.py --data ml/configs/rdd2022.yaml --model yolov8n.pt --epochs 50 --imgsz 640
```

## 4. Evaluate & Export
```bash
python ml/scripts/evaluate.py --weights ml/experiments/runs/roadguard_baseline/weights/best.pt
python ml/scripts/export_model.py --weights ml/experiments/runs/roadguard_baseline/weights/best.pt --format onnx
```

## 5. Enable Live Inference in Backend
Set `AI_MODEL_WEIGHTS_PATH` in `.env` to the path of your trained `best.pt` file and restart the FastAPI server.
