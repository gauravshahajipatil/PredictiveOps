# PredictiveOps

An end-to-end industrial predictive-maintenance decision-support application with a FastAPI backend, PostgreSQL, React/TypeScript dashboard, sensor ingestion, baseline failure-risk scoring, anomaly screening and maintenance workflow.

## Run with Docker (recommended)

1. Install Docker Desktop and start it.
2. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
3. From this folder run:

```bash
docker compose up --build
```

4. Open the web UI at http://localhost:5173 and API docs at http://localhost:8000/docs.
5. Create the first account. The first registered account is assigned the administrator role.

## Run locally on Windows PowerShell

Backend:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Without `DATABASE_URL`, the backend uses SQLite for a lightweight local development mode. Docker Compose uses PostgreSQL.

## Sensor CSV format

Required columns: `timestamp,sensor_name,value`; optional `unit`.

Example:

```csv
timestamp,sensor_name,value,unit
2026-12-12T08:00:00Z,temperature,71.2,C
2026-12-12T08:00:00Z,vibration,3.4,mm/s
2026-12-12T08:00:00Z,pressure,5.8,bar
2026-12-12T08:00:00Z,current,12.4,A
2026-12-12T08:00:00Z,rpm,1440,rpm
```

Add an equipment record, then import its sensor file from Sensor Data. Use the Equipment page to trigger a prediction. Maintenance recommendations are created for elevated baseline risk and can be updated in Maintenance.

## Implemented API

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/dashboard`
- `GET/POST /api/equipment`, `GET /api/equipment/{id}`
- `POST /api/equipment/{id}/sensors`
- `POST /api/readings`, `GET /api/readings?equipment_id=...`
- `POST /api/ingestion/upload?equipment_id=...`
- `POST /api/equipment/{id}/predict`, `GET /api/predictions`
- `POST /api/equipment/{id}/analyze-anomalies`, `GET /api/anomalies`
- `GET /api/maintenance`, `PATCH /api/maintenance/{id}`
- `GET /api/models`, `POST /api/models/train-baseline`

## Important model and safety limitations

The included Random Forest and Isolation Forest are trained/fit on generated synthetic demonstration data so the application can be exercised without external dataset downloads. Metrics shown for this model are synthetic holdout metrics and must not be interpreted as real-world performance. The current predictor uses a fixed illustrative sensor feature schema and demonstration reference values. It does not yet implement calibrated failure-within-horizon labels, production SHAP explanations, validated RUL, site-specific threshold calibration, model approval/rollback, streaming MQTT, Celery/Redis, MLflow, Prometheus/Grafana, email delivery, or industrial gateway drivers. The anomaly route is a demonstration screening path, not a production multivariate diagnosis. No machine safety decision should be made from these outputs without domain validation and human review.

Before production: rotate secrets, configure TLS and secure CORS, use managed PostgreSQL/backups, add migrations, rate limits, audit logs, tenant isolation and authorization policies, validate datasets with time/equipment-aware splits, calibrate models, perform site-disjoint testing, and commission hardware integrations with the plant's controls and safety teams.

## One-click demo data

After registering and signing in, call `POST /api/demo/seed` from the interactive API docs with the Bearer token. This creates a `DEMO-MOTOR-001` asset and simulated sensor observations (only once). The generated readings carry `source=simulated`; they are not physical sensor telemetry.

## Visual redesign (December 2026)

The frontend has been art-directed around a light industrial editorial system rather than a generic dark SaaS dashboard:

- Warm stone canvas, graphite/forest typography and restrained copper accents.
- Reworked navigation, authentication, page hierarchy, tables, forms, empty states and responsive layouts.
- A custom industrial motor illustration with perspective depth and restrained motion; no heavy WebGL dependency is required.
- Reduced-motion support and keyboard focus-visible states.
- Live Monitoring now requests actual ingested readings for the selected equipment and renders the selected sensor series. The overview's decorative 24-hour chart remains explicitly labelled illustrative sample data.
- Appearance is intentionally fixed to the requested light theme; there is no dark-mode toggle.

### Frontend validation note

The frontend TypeScript/JSX sources passed a syntax/transpile check and a TypeScript check using temporary ambient declarations for the unavailable packages. A full Vite production build could not be run in this environment because `npm install` timed out and dependencies were not available locally. Install the pinned dependencies with `npm install` in `frontend/`, then run `npm run build`.

The backend source passed Python bytecode compilation. Backend pytest collection could not complete in this environment because the `python-jose` dependency was not installed. Install `backend/requirements.txt` before running `PYTHONPATH=. pytest -q` from `backend/`.
