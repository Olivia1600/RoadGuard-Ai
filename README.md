# RoadGuard AI

**Intelligent Computer Vision-Based Road Damage Detection, Severity Assessment and Geospatial Maintenance Management System**

---

## Overview

RoadGuard AI is a full-stack, research-oriented platform built for automated road surface defect detection, visual severity estimation, duplicate report clustering, GIS monitoring, and 8-stage municipal maintenance management.

### Key Capabilities
- **AI Road Damage Detection**: Modular Ultralytics YOLO pipeline supporting single images, batch uploads, video surveys (with temporal centroid tracking to avoid double-counting), and throttled WebSocket live camera inspection.
- **Explainable Visual Severity**: Computes `LOW`, `MEDIUM`, `HIGH`, and `CRITICAL` estimates from relative bounding-box area, damage category weight, and detection confidence (explicitly labeled as visual estimates without claiming physical depth from RGB imagery).
- **Duplicate Report Detection**: Combines Haversine GPS proximity, perceptual image hashing (`imagehash.phash`), and category matching to surface duplicate candidates for officer review.
- **Geospatial GIS Dashboard**: Interactive Leaflet map with severity color coding, density overlay, category/status filters, and Nominatim reverse geocoding.
- **Maintenance & Before/After Verification**: 8-stage Kanban & table workflow (`REPORTED → INSPECTED → APPROVED → ASSIGNED → IN_PROGRESS → REPAIRED → VERIFIED → CLOSED`) with an interactive before-and-after repair slider and full audit trail.
- **Research & Model Evaluation**: Experiment comparison dashboard for Precision, Recall, F1, mAP@50, mAP@50-95, latency, and confusion matrices.

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite fallback)
```bash
cd backend
.\venv\Scripts\activate      # Windows (or source venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.

### 2. Frontend (React + Vite + Tailwind CSS)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Docker Compose (PostgreSQL + PostGIS + Backend + Frontend)
```bash
docker compose up --build
```

---

## Demo Accounts
Seeded automatically on first startup:
- **Citizen**: `citizen@roadguard.ai` / `Citizen@123`
- **Inspection Officer**: `officer@roadguard.ai` / `Officer@123`
- **Administrator**: `admin@roadguard.ai` / `Admin@123`

---

## Documentation
- [Architecture](docs/architecture.md)
- [Database Schema](docs/database.md)
- [API Reference](docs/api.md)
- [Model Training & Setup](docs/model_training.md)
- [Research Methodology](docs/research_methodology.md)
