# Database Schema

Core tables defined in `backend/app/models/entities.py`:

- `users`: User accounts, bcrypt hashes, roles (`citizen`, `officer`, `admin`), preferences.
- `damage_categories`: Standardized RDD2022 pavement defect classes and severity weights.
- `road_reports`: Submitted reports, GPS coordinates (indexed), image/video paths, perceptual hash (`image_phash`), severity estimate, workflow status, and inference metadata.
- `damage_detections`: Bounding boxes, class labels, confidence scores, uncertainty flags, and video `track_id`s.
- `duplicate_reports`: Candidate pairs with similarity score, Haversine distance (meters), and human `review_status`.
- `maintenance_tasks`: Assigned team, priority, 8-stage `status`, target completion, and timestamps.
- `maintenance_status_history`: Immutable audit trail of all status transitions.
- `repair_records`: Before/after image paths, inspector verification status, and remarks.
- `model_versions` & `model_experiments`: Model registry and evaluation metrics (Precision, Recall, F1, mAP@50, mAP@50-95, latency, confusion matrix, and `is_sample_demo` flag).
- `notifications` & `audit_logs`: In-app alerts and security/workflow audit records.
