# System Architecture

RoadGuard AI follows a layered, modular architecture:

1. **Presentation Layer (`frontend/`)**:
   - React 19 + TypeScript + Vite + Tailwind CSS v4.
   - TanStack Query for server-state caching, React Hook Form + Zod for client validation, Leaflet for GIS mapping, and Recharts for analytics.
   - PWA support via `manifest.webmanifest` and `sw.js` (caches static assets only; never caches sensitive API responses or media).
2. **API & Business Logic Layer (`backend/app/`)**:
   - FastAPI with modular routers (`auth`, `dashboard`, `detection`, `reports`, `geospatial`, `duplicates`, `maintenance`, `research`, `notifications`).
   - JWT Bearer authentication with bcrypt password hashing and backend RBAC (`citizen`, `officer`, `admin`).
   - Sliding-window rate limiting on auth endpoints and sanitized local/cloud storage abstraction.
3. **AI & Computer Vision Layer (`backend/app/ai/` & `ml/`)**:
   - Decoupled `RoadDamageDetector` service. When trained RDD2022 YOLO weights are configured via `AI_MODEL_WEIGHTS_PATH`, it executes real inference; when unconfigured, it reports `MODEL_UNCONFIGURED` cleanly without fabricating detections.
4. **Persistence Layer**:
   - SQLAlchemy 2.0 + Alembic migrations supporting PostgreSQL/PostGIS in production and SQLite fallback for local development.
