# TrafficTwin AI — Product Requirements (Stage 02)

**Status:** Approved by all five members on 21 Dec 2026 (verbal approval, recorded by Gayashan)
**Prepared:** 21 Dec 2026 by Gayashan with Claude Code
**Finish target:** whole product, evidence and report complete by **20 Jan 2027**; submission 25 Jan 2027
**Reads with:** `PROJECT_CONTEXT.md` (scope and rules), `docs/architecture/ARCHITECTURE.md` (Stage 03), `docs/planning/IMPLEMENTATION_PLAN.md` (Stage 04)

## 1. Product in one paragraph

TrafficTwin AI is a web application that helps a traffic planner (1) look at recorded traffic from road video, taxi GPS and freeway sensors, (2) forecast speed and flow 15, 30 and 60 minutes ahead at a sensor, and (3) test "what if this road is closed?" by running SUMO or by asking a trained ML surrogate for an instant estimate. Every number on screen is labelled as **observed**, **simulated**, **ML estimate**, **forecast (replay)** or **synthetic**.

## 2. Users and goals

| User | Goal | Main pages |
|---|---|---|
| Traffic planner / engineer | Compare normal and closure scenarios before acting | Scenario Simulator, Scenario Comparison |
| Operations analyst | See near-future speed or flow at a sensor | Forecasting, GPS & Sensors |
| Researcher / student | Inspect data, models and evaluation honestly | Dataset Explorer, Model Evaluation |
| Evaluation panel (immediate audience) | Verify the ML work is real, evaluated and reproducible | Model Evaluation, About / Reports |

## 3. Decisions taken in this package (for approval)

| ID | Decision | Why |
|---|---|---|
| D1 | Finish target moves to **20 Jan 2027**; 21–24 Jan are for rehearsal only. | Gayashan's instruction, 21 Dec. |
| D2 | Calibration and flow forecasting use **LargeST** (historical PeMS flow, Bay Area) as the primary data. The live-feed archive is used only if Hesara's cloud collector has complete days. | The laptop collector stopped on 10 Dec, so the 11 and 14–18 Dec fit days were not captured locally. Historical data removes the dependency on collection. |
| D3 | Every module is built to its **minimum target** (`PROJECT_CONTEXT.md` §4). Detector fine-tuning is planned work for Gayashan (TT-053; agreed by all five members, reported by Gayashan on 24 Dec 2026). Multiple closures and hosted deployment are **stretch** and start only after the core task of that member is done. | ~30 days of part-time work. |
| D4 | Code licence: **Apache-2.0** (matches RF-DETR; no AGPL dependencies). | Closes open question Q9; all five must agree. |
| D5 | Stack: Next.js + FastAPI + SQLite + Docker Compose (details in Stage 03). No PostgreSQL, Redis or authentication. | Smallest stack that meets the requirements. |
| D6 | Corridor (Q5) is chosen by Lasal and Yasith in task TT-007, by sensor coverage in PEMS-BAY and LargeST and an existing detour in OSM. | One shared geography for forecasting, calibration and OSM closures. |
| D7 | `main` is protected: every change by pull request with one human approval and green CI. | Closes the open question from Stage 01. |
| D8 | Each member owns one ML experiment end to end (RQ1, RQ2, RQ3, RQ5, RQ6) as in `APPROVAL_RECORD.md` §5. | Assignment marks the ML component. |

## 4. Research questions (ML experiments)

| RQ | Owner | Question | Data | Baselines | Metrics |
|---|---|---|---|---|---|
| RQ1 | Lasal | Can regression surrogates estimate held-out SUMO outcomes accurately and much faster than simulation? | Six-node benchmark v1 (240 runs) and v2 (Latin hypercube, 4–5 factors) | Dummy mean, per-closure constant, piecewise interpolation | MAE, RMSE, R² per target and closure state; seed-noise floor; ms per query vs SUMO seconds |
| RQ2 | Yasith | How well do direct RF/GBM models forecast speed 15/30/60 min ahead? | PEMS-BAY, ≥5 corridor sensors | Persistence, seasonal (same time last week) | MAE, RMSE by horizon, sensor, peak/off-peak; both splits (70/15/15 and standard 70/10/20) |
| RQ3 | Gayashan | How accurately does a pretrained detector + tracker count vehicles per direction, and how much does threshold tuning and fine-tuning help? | Team-recorded clips with manual counts | Pretrained RF-DETR at default thresholds | Count MAE per direction and class, relative error, FPS |
| RQ5 | Hesara | How well can flow be forecast 15/30/60 min ahead at corridor stations? | LargeST flow (corridor stations) | Persistence, historical mean by time of day | MAE, RMSE by horizon and station |
| RQ6 | Pasindu | Can trip travel time be predicted from what is known at trip start? | Porto taxi (bounded subset) | Mean by hour; distance ÷ median speed | MAE, RMSE by trip length and time of day |

Shared rules: test data is never used for tuning; chronological or group splits with no leakage; every result is compared with its baseline; negative results are reported.

## 5. Functional requirements (user stories with acceptance criteria)

Priority: **M** = must for 20 Jan, **S** = should, **C** = stretch.

### 5.1 Simulation and scenarios
| ID | Story | Acceptance criteria | Pri |
|---|---|---|---|
| FR-SIM-1 | As a planner I run the six-node benchmark with a demand level and closure flag. | Job runs headless SUMO; result shows requested/departed/arrived/unfinished counts, mean speed, total delay, journey time, completion rate; seed and versions stored. | M |
| FR-SIM-2 | As a planner I get an instant ML estimate for a benchmark scenario. | `/predictions/scenario` returns predictions with model ID, units and a "supported domain" flag; out-of-range demand is refused with a clear message. Warm response under 200 ms (measured). | M |
| FR-SIM-3 | As a planner I close a road on a real OSM corridor map. | Only eligible edges (≥5) can be selected; invalid selections are refused; normal and closure runs both complete; no-route/unserved demand is reported. | M |
| FR-SIM-4 | As a planner I compare normal and closure side by side. | Same demand and seed; metrics with units; detour usage shown; labels say simulated vs ML estimate. | M |
| FR-SIM-5 | Multiple or timed closures. | — | C |

### 5.2 Forecasting and sensors
| ID | Story | Acceptance criteria | Pri |
|---|---|---|---|
| FR-FC-1 | As an analyst I pick a sensor, an origin time and see 15/30/60-min speed forecasts. | Chart shows history and forecasts; model version, data period and "replay" label shown; origin must be inside the test period. | M |
| FR-FC-2 | As an analyst I see flow forecasts for a corridor station. | Same as FR-FC-1 for flow (RQ5 model). | M |
| FR-SEN-1 | As an analyst I browse sensor time series with gaps and quality flags. | Missing intervals visible, never filled with zeros; units and time zone shown. | M |
| FR-CAL-1 | As a researcher I see uncalibrated vs calibrated simulation against observed counts on held-out intervals. | Shows fitted parameters, fit and hold-out windows, count MAE/RMSE and GEH (hourly); synthetic demonstrations labelled synthetic. | M |

### 5.3 CCTV and GPS
| ID | Story | Acceptance criteria | Pri |
|---|---|---|---|
| FR-CV-1 | As an analyst I run vehicle counting on an approved sample clip. | Job produces annotated replay, counts per direction and class per interval, FPS; uploads capped in size and duration. | M |
| FR-CV-2 | As a researcher I see counting accuracy against manual counts. | Count MAE and relative error on the held-out interval; pretrained vs tuned vs fine-tuned. | M |
| FR-GPS-1 | As an analyst I see aggregate travel speeds from taxi trajectories. | Aggregates by area/time bucket on a map; no individual trips exposed; data source labelled Porto. | M |
| FR-GPS-2 | As an analyst I get a predicted travel time for a trip start. | Prediction with model version and supported-input check. | S |

### 5.4 Platform
| ID | Story | Acceptance criteria | Pri |
|---|---|---|---|
| FR-PLT-1 | Dashboard links every module and shows data status. | Each card shows source, period and label; no placeholder numbers. | M |
| FR-PLT-2 | Model Evaluation page shows every experiment's results. | Reads `EvaluationArtifact` files; baseline vs model; limitations listed. | M |
| FR-PLT-3 | Dataset Explorer lists every dataset manifest. | Source, licence, period, splits, sample rows. | M |
| FR-PLT-4 | Long jobs (SUMO, CV) run in the background with status. | `JobStatus` queued/running/succeeded/failed; failures show a reason. | M |
| FR-PLT-5 | About / Reports page with method, team contributions and limitations. | Links to model cards and evidence. | S |

## 6. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 Reproducibility | One command starts the app (`docker compose up`); every dataset and model has a manifest (source, licence, version/checksum, split); seeds fixed. |
| NFR-2 Honesty | Labels on every number; no fabricated results; unmet requirements listed in the release manifest. |
| NFR-3 Testing | Unit tests for every module; contract tests against `contracts/`; Playwright smoke test of the main journeys; CI green on `main`. |
| NFR-4 Security | No shell strings from users; upload limits; SUMO time/concurrency caps; secrets only in `.env`; no faces, plates or raw trajectories published. |
| NFR-5 Performance | Surrogate warm inference < 200 ms; forecast request < 1 s; page load < 3 s on a team laptop (measured, not assumed). |
| NFR-6 Licensing | Apache-2.0 code; dataset and model licences recorded; no AGPL. |
| NFR-7 Accessibility | Readable contrast, keyboard navigation for main controls, units and legends on every chart. |

## 7. Out of scope

Live feeds presented as live, city-wide networks, signal control, authentication, paid hosting, LSTM/GNN/RL, licence-plate or face recognition, any work after submission.

## 8. Traceability

Each requirement maps to tasks in `docs/planning/IMPLEMENTATION_PLAN.md` (column "Req"). A requirement is done only when its task's acceptance criteria pass with real evidence.

## 9. Approval

| Member | Role in this document | Approved (date) |
|---|---|---|
| Gayashan | Author, CV | Approved — 21 Dec 2026 |
| Lasal | Simulation requirements | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Yasith | Forecasting requirements | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Hesara | Sensors, calibration, backend | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Pasindu | GPS, frontend | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
