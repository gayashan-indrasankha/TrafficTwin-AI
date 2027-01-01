# TrafficTwin AI — System Architecture and Contracts (Stage 03)

**Status:** Approved by all five members on 21 Dec 2026 (verbal approval, recorded by Gayashan)
**Prepared:** 21 Dec 2026 by Gayashan with Claude Code
**Reads with:** `docs/requirements/PRD.md`, `PROJECT_CONTEXT.md` §9

## 1. Stack decision

| Layer | Choice | Notes |
|---|---|---|
| Frontend | Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui | One UI only; no Streamlit unless the frontend becomes a blocker. |
| Maps / charts | MapLibre GL JS (OSM tiles with attribution) + Recharts | Report figures with matplotlib. |
| API | Python 3.11, FastAPI, Pydantic v2 | OpenAPI generated from code and checked against `contracts/`. |
| Persistence | SQLite (jobs, runs, analyses) + files under `artifacts/` (Parquet/CSV/JSON) | No PostgreSQL/PostGIS. |
| Jobs | In-process worker thread pool (max 2 concurrent) with job state in SQLite | No Redis/Celery. |
| Simulation | Eclipse SUMO 1.29 headless via `subprocess` argument lists; `netconvert` for OSM | TraCI not needed. |
| ML | pandas, NumPy, scikit-learn, optional XGBoost; joblib artifacts (trusted, our own only) | |
| CV | OpenCV, `rfdetr` (Apache-2.0, **without** `[plus]`), `trackers` (ByteTrack, Apache-2.0), `supervision` (boxes and drawing); own line counter in `cv/` | No Ultralytics (AGPL). |
| Tests | pytest, Vitest, Playwright | |
| Delivery | Docker Compose (`api`, `web`), GitHub Actions CI | Local demo; hosting is stretch. |

Version pins are set in Stage 05 (TT-010) after each member installs and runs the pinned versions.

## 2. Repository layout

```text
TrafficTwin-AI/
├── AGENTS.md  CLAUDE.md  LICENSE  README.md  PROJECT_CONTEXT.md  .env.example
├── contracts/            # JSON Schemas + example fixtures (source of truth for shapes)
├── backend/app/          # FastAPI: routers/, services/, jobs/, db.py, settings.py
├── simulation/           # networks/, runner.py, metrics.py, benchmark/, osm/, calibration/
├── ml/common/            # shared evaluation module (Yasith), splits, plotting
├── ml/surrogate/  ml/forecast_speed/  ml/forecast_flow/  ml/gps_travel_time/
├── ingestion/            # sensors/, gps/, video/ adapters + quality checks
├── cv/                   # counting pipeline, thresholds, fine-tuning
├── frontend/             # Next.js app
├── data/fixtures/        # small permitted samples + manifests only
├── artifacts/            # model/eval metadata (large files git-ignored)
├── docs/                 # discovery, requirements, architecture, research, planning, testing, decisions
├── tests/                # cross-module and contract tests
└── infrastructure/       # docker-compose.yml, Dockerfiles, CI
```

Raw data lives outside the repo (`D:\TrafficTwin-data` or each member's equivalent), path set by `TT_DATA_DIR` in `.env`.

## 3. Components and data flow

```text
 Raw data (outside repo)      Offline (scripts, notebooks)            Online (API)
 ───────────────────────      ────────────────────────────            ────────────
 PEMS-BAY  ───────────────▶ ingestion/sensors ─▶ ml/forecast_speed ─▶ /forecasts
 LargeST   ───────────────▶ ingestion/sensors ─▶ ml/forecast_flow  ─▶ /forecasts
                                    └──────────▶ simulation/calibration ─▶ /calibrations
 Porto taxi ──────────────▶ ingestion/gps ─────▶ ml/gps_travel_time ─▶ /gps
 Team clips ──────────────▶ cv/ (RF-DETR+ByteTrack) ────────────────▶ /video/analyses (job)
 Six-node + OSM networks ─▶ simulation/runner ─▶ benchmark datasets ─▶ ml/surrogate ─▶ /predictions/scenario
                                    └──────────────────────────────────▶ /simulations (job)
                                    All evaluations ─▶ EvaluationArtifact JSON ─▶ /evaluations
```

Rules: training is offline and produces versioned artifacts plus manifests; the API only loads artifacts. Datasets from different places stay in separate **workspaces** (`bay-area`, `porto`, `team-cctv`, `six-node`) and are never joined.

## 4. Contracts (JSON Schema in `contracts/`, owners sign before parallel work)

Common fields everywhere: `schema_version`, units in field names (`_kmh`, `_s`, `_vph`), timestamps ISO-8601 UTC, and a `label` enum: `observed | simulated | ml_estimate | forecast_replay | synthetic`.

| Contract | Key fields | Owner |
|---|---|---|
| `NetworkSpec` | `network_id`, `version`, `kind` (six_node/osm), `workspace`, `edges[]` (id, geometry GeoJSON, length_m, lanes, speed_kmh), `eligible_closures[]`, `attribution` | Lasal |
| `ScenarioSpec` | `network_id`, `network_version`, `demand_vph` (or factor dict for v2), `closed_edges[]`, `seed`, `sim_end_s`, `route_policy` | Lasal |
| `SimulationResult` | `run_id`, `scenario`, `requested/loaded/departed/arrived/unfinished/teleport_count`, `mean_speed_kmh`, `mean_entry_wait_s`, `mean_time_loss_s`, `mean_total_delay_s`, `mean_journey_time_s`, `completion_rate`, `trips_via_detour`, `run_status`, `runtime_s`, `sumo_version` | Lasal |
| `SurrogateRequest/Result` | request = scenario inputs; result = `model_id`, `model_version`, `predictions{metric: value}`, `in_supported_domain`, `label: ml_estimate` | Lasal |
| `Observation` | `source_id`, `workspace`, `location_id`, `timestamp_utc`, `interval_s`, `metric`, `value`, `unit`, `quality_flag`, `dataset_version` | Hesara |
| `ForecastRequest/Result` | `source_id`, `location_id`, `metric` (speed/flow), `origin_utc`, `horizons_min[15,30,60]`, `values[]`, `model_id`, `history[]`, `label: forecast_replay` | Yasith (speed), Hesara (flow) |
| `CalibrationResult` | `network_id`, `mapping[]` (sensor→edge), `params`, `fit_window`, `holdout_window`, `metrics` (uncalibrated vs calibrated count MAE/RMSE, GEH), `data_label` (observed/synthetic) | Hesara |
| `VideoAnalysis` | `analysis_id`, `clip_id`, `line_zones[]`, `counts[]` (interval, direction, class, count), `fps`, `model_id`, `thresholds`, `annotated_video_ref` | Gayashan |
| `GpsAggregate` / `TravelTimePrediction` | cell/time-bucket speeds with counts; prediction with `model_id`, inputs echo | Pasindu |
| `JobStatus` | `job_id`, `type`, `state` (queued/running/succeeded/failed/canceled), `progress`, `error`, `result_ref`, `created/started/finished_utc` | Hesara |
| `EvaluationArtifact` | `experiment` (RQ id), `dataset_id`, `split`, `model_id`, `baselines[]`, `metrics[]` (target, horizon/group, value), `environment`, `limitations[]` | Yasith |
| `DatasetManifest` | `dataset_id`, `source_url`, `licence`, `geography`, `time_zone`, `period`, `interval_s`, `checksum`, `splits`, `limitations` | Hesara |

## 5. API routes (v1, prefix `/api/v1`)

| Route | Method | Purpose | Owner |
|---|---|---|---|
| `/health` | GET | Liveness and versions | Gayashan |
| `/jobs/{id}` | GET | Job status | Gayashan |
| `/networks`, `/networks/{id}` | GET | NetworkSpec incl. GeoJSON | Lasal |
| `/simulations` | POST | Start SUMO job (ScenarioSpec) → JobStatus | Lasal |
| `/simulations/{run_id}` | GET | SimulationResult | Lasal |
| `/predictions/scenario` | POST | Surrogate estimate | Lasal |
| `/observations` | GET | Filter by workspace, location, metric, period | Hesara |
| `/forecasts` | POST | Speed or flow forecast (replay) | Yasith / Hesara |
| `/calibrations/{id}` | GET | CalibrationResult | Hesara |
| `/video/clips` | GET/POST | Approved clips, model versions and limits / upload an approved clip | Gayashan |
| `/video/analyses` | POST/GET | Start counting job on an approved clip / results | Gayashan |
| `/video/analyses/{id}`, `/video/analyses/{id}/replay`, `/video/analyses/{id}/accuracy` | GET | VideoAnalysis, annotated video, comparison with the manual count | Gayashan |
| `/video/live` | POST | Play an approved clip with detection in every frame (stream of pictures, boxes and counts; not saved) | Gayashan |
| `/video/accuracy` | GET | Saved EvaluationArtifact of the final RQ3 test | Gayashan |
| `/gps/aggregates`, `/gps/predictions` | GET/POST | GPS analytics and travel-time estimate | Pasindu |
| `/evaluations`, `/datasets` | GET | EvaluationArtifacts and manifests | Yasith |

Errors use one shape: `{ "error": { "code", "message", "details" } }`, HTTP 400 for invalid input, 422 for unsupported domain, 404, 500.

## 6. Pages → routes

| Page | Uses | Owner |
|---|---|---|
| Dashboard | `/health`, `/datasets`, `/evaluations` | Pasindu |
| Scenario Simulator + Comparison | `/networks`, `/simulations`, `/predictions/scenario`, `/jobs` | Lasal |
| Forecasting | `/forecasts`, `/observations` | Yasith (speed tab), Hesara (flow tab) |
| GPS & Sensors | `/gps/*`, `/observations` | Pasindu (GPS), Hesara (sensors) |
| CCTV Analytics | `/video/*`, `/jobs` | Gayashan |
| SUMO & Calibration | `/calibrations`, `/simulations` | Hesara |
| Model Evaluation, Dataset Explorer, About | `/evaluations`, `/datasets` | Yasith (Model Evaluation, Dataset Explorer), Pasindu (About) |

Pasindu owns the shell and shared components; each owner builds their own page inside it.

## 7. Jobs, limits and security

- Job worker: 2 concurrent jobs, SUMO run limit 3,600 simulated s, CV clip ≤ 200 MB and ≤ 5 min, one clip at a time (one GPU). Only clips from the approved list are counted, and an upload is kept only when it passes the type, size and length checks and its checksum is on that list.
- Subprocess calls use argument lists and a per-job temp directory; no user paths.
- Secrets only in `.env` (never committed); `.env.example` documents every variable.
- Public demo shows aggregates only: no faces or plates (blur if visible), no raw trajectories.

## 8. Testing strategy

| Level | Tool | Minimum |
|---|---|---|
| Unit | pytest / Vitest | Every module's core functions, incl. fixture trajectories and metric formulas |
| Contract | pytest + jsonschema | Every API response validates against `contracts/` |
| Integration | pytest | API → runner → SUMO on six-node; API → model artifacts |
| End-to-end | Playwright | Scenario run, forecast view, CV result view, evaluation page |
| CI | GitHub Actions | Lint, tests (SUMO-dependent tests skipped if SUMO absent, run locally), frontend build |

## 9. Architecture decision records (to file in `docs/decisions/`)

ADR-001 stack (D5) · ADR-002 SQLite + in-process jobs · ADR-003 LargeST for calibration and flow (D2) · ADR-004 Apache-2.0 and no AGPL (D4) · ADR-005 workspaces never joined.

## 10. Sign-off

Each contract owner signs the contracts they own; all five sign the stack.

| Member | Signed (date) |
|---|---|
| Gayashan | Approved — 21 Dec 2026 |
| Lasal | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Yasith | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Hesara | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Pasindu | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
