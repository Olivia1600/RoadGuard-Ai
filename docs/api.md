# API Reference

Interactive OpenAPI/Swagger documentation is served at `http://localhost:8000/docs` when the backend is running.

## Endpoint Groups
- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `PUT /api/auth/me`, `POST /api/auth/change-password`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`
- **Dashboard**: `GET /api/dashboard/public-stats`, `GET /api/dashboard/summary`, `GET /api/dashboard/trends`, `GET /api/dashboard/damage-distribution`, `GET /api/dashboard/severity-distribution`
- **Detection**: `GET /api/detection/model-status`, `POST /api/detection/image`, `POST /api/detection/batch`, `POST /api/detection/video`, `GET /api/detection/{id}`, `WS /ws/detection/live`
- **Reports**: `POST /api/reports`, `GET /api/reports`, `GET /api/reports/{id}`, `PUT /api/reports/{id}`, `DELETE /api/reports/{id}`, `GET /api/reports/export/csv`, `GET /api/reports/export/pdf`
- **Geospatial**: `GET /api/map/reports`, `GET /api/map/nearby`, `GET /api/map/heatmap`, `POST /api/map/reverse-geocode`
- **Duplicates**: `POST /api/duplicates/check`, `GET /api/duplicates/{report_id}`, `POST /api/duplicates/{id}/confirm`, `POST /api/duplicates/{id}/reject`
- **Maintenance**: `POST /api/maintenance`, `GET /api/maintenance`, `GET /api/maintenance/{id}`, `PUT /api/maintenance/{id}/status`, `POST /api/maintenance/{id}/assign`, `POST /api/maintenance/{id}/repair-evidence`, `POST /api/maintenance/{id}/verify`
- **Research**: `GET /api/research/categories`, `GET /api/research/models`, `GET /api/research/experiments`, `GET /api/research/metrics`, `POST /api/research/experiments`
- **Notifications**: `GET /api/notifications`, `PUT /api/notifications/{id}/read`, `PUT /api/notifications/read-all`
