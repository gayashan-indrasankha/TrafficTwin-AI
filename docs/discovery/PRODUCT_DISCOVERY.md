# TrafficTwin AI — Product Discovery (Stage 01)

**Status:** Draft for team approval · **Date:** 2026-12-09 · **Prepared by:** Claude Code with M01; to be independently reviewed with Codex
**Companion:** [`FEASIBILITY_AND_DATA.md`](FEASIBILITY_AND_DATA.md) (evidence, spikes, data plan, risks, Day 1–2 tasks)
**Authority:** `PROJECT_CONTEXT.md` v1.0. This file records discovery decisions and evidence; it does not replace the PRD, architecture or ML protocol.

---

## 1. Academic status (verified 2026-12-09)

| Item | Status | Evidence |
|---|---|---|
| Idea submission | **Submitted as Group 11** (row 52 of the idea sheet), 131 words. The sheet is still editable and the deadline has not passed (M01). | Idea sheet read through the Drive connector on 2026-12-09 |
| Submitted scope | Simulation-first: SUMO data, regression surrogates, closures, web app. It explicitly lists "real-world traffic data integration, live monitoring, advanced forecasting" as **future** work. | Same |
| Scope change | The expanded scope **extends** the submitted idea rather than replacing it. Team decision: update the description; lecturer approval is not required. | M01, 2026-12-09 |
| Sheet edit | M01 updates the sheet **manually**. No agent writes to it. | M01 instruction |
| Rubric and AI-assistance policy | **Open** academic questions. | §7 |
| Sprint | Day 1 = **2026-12-10**, Day 14 = **2026-12-23**. The team may extend to a **hard stop on 2027-01-15**. Submission is tentatively 2027-01-25. | M01 |

### 1.1 Proposed updated idea text (for manual entry)

**Title:** TrafficTwin AI: An AI-Powered Traffic Simulation, Short-Term Forecasting and What-If Scenario Analysis Platform

**Description (141 words):**

> TrafficTwin AI is a traffic decision-support platform combining machine learning, computer vision and SUMO traffic simulation to help planners evaluate road interventions before real-world implementation. Supervised regression models trained on reproducible SUMO experiments act as fast surrogates, estimating speed, delay, journey time and completion rate under varying demand and road closures. Users select roads to close on a real OpenStreetMap network and compare simulated outcomes. Separate time-series models forecast traffic 15, 30 and 60 minutes ahead using recorded freeway sensor data, and the simulation is calibrated against matching sensor observations. A pretrained detector and tracker count vehicles in recorded road video, while recorded GPS trajectories provide travel-speed analytics. An interactive web application visualises road networks, observations, forecasts and scenario comparisons. Models are evaluated against simple baselines using MAE, RMSE, R², vehicle-counting error and runtime, clearly distinguishing measured, simulated and predicted results.

This drops "Digital Twin" from the submitted title. `PROJECT_CONTEXT.md` §1 allows "digital twin" only once a synchronized feed and validated calibration are demonstrated, and the report can still say "simulation-based digital twin prototype". The text promises calibration *against matching observations*, not *validated* calibration. Keep the old title if the team prefers it.

## 2. Problem and users

**Problem hypothesis (not a verified market gap):** Planners and researchers want to compare interventions, such as closing a road, without disrupting real traffic. Detailed simulation takes setup time and expertise, and observed traffic data is fragmented across video, GPS and detector sources. TrafficTwin tests whether one provenance-aware workflow, combining observation, forecasting, simulation and an ML surrogate, adds practical value.

**Representative users:** traffic engineers, urban-planning analysts, road-works planners, researchers and students. **Immediate audiences:** the university panel and portfolio reviewers.

**Primary journey:** pick a workspace → inspect observations and their provenance → view 15/30/60-min forecasts → configure normal vs closure scenarios → compare simulated and ML-estimated outcomes → review uncertainty, evaluation and limits.

## 3. Existing solutions and differentiation

*From general domain knowledge. Each claim must be cited from primary sources in the final report; a literature pass is assigned to M03 on Day 2.*

| Category | Examples | Gap TrafficTwin targets |
|---|---|---|
| Commercial microsimulation | PTV Vissim, Aimsun Next | Licensed, expert-operated; no bundled ML surrogate or observation pipeline for students |
| Open-source simulation | Eclipse SUMO (used here), MATSim | Powerful engines, but scenario comparison, surrogate and forecasting are not one guided workflow |
| Traffic forecasting research | DCRNN on METR-LA/PEMS-BAY ([repo](https://github.com/liyaguang/DCRNN)) and successor graph models | Research code, not an end-user product; usually no link to what-if simulation |
| Consumer traffic services | Navigation-app traffic layers | Observe and forecast only; no intervention analysis; proprietary |

**Differentiation (claimed only once it's built and measured):** one application that keeps **observation, forecasting and what-if simulation strictly separate yet connected**, labels provenance on every value (measured, simulated, ML-estimated, forecast), and evaluates every ML component honestly against simple baselines.

## 4. ML research questions

| # | Question | Data | Primary baseline |
|---|---|---|---|
| RQ1 | Can regression surrogates estimate held-out SUMO scenario outcomes (speed, time loss, journey time, completion) with useful accuracy and lower per-query latency than simulation? | 240-run six-node benchmark; later an OSM-corridor dataset | Dummy mean; piecewise-linear interpolation by closure state |
| RQ2 | Do direct horizon-specific tree models beat persistence for 15/30/60-min speed forecasts on corridor sensors? | PEMS-BAY 2017, 5-min speed (verified) | Last-value persistence; seasonal persistence |
| RQ3 | How accurately does a pretrained detector plus tracker count line crossings by direction and class on our own recorded clip? | Team-recorded clip + manual counts | Manual count (ground truth) |
| RQ4 | Does fitting a small set of demand/route parameters reduce simulated-vs-observed count and speed error on held-out intervals of the same corridor? | Collected PeMS feed (flow+speed) + LargeST fallback | Uncalibrated simulation |

RQ1 and RQ2 are the substantive independently trained ML contributions. RQ3 applies a pretrained model with independent evaluation. RQ4 is optimisation and validation.

**Pilot evidence relevant to RQ1** (see the feasibility doc, §3): one six-node run takes **0.18–0.37 s** wall-clock on M01's laptop. A surrogate "speedup" is therefore measured against a sub-second simulation; its practical value is easier to argue on the larger OSM corridor. Report this honestly and do not market the six-node speedup.

## 5. Scope decisions (discovery)

| Decision | Choice | Rationale |
|---|---|---|
| D1 Real-data workspace | **Bay Area PeMS freeway corridor** (candidates: SR-87 or a US-101 segment, San José). Forecasting, calibration and OSM closures share **one site**. | Only option with verified, lawful, same-site sensor data inside 14 days |
| D2 Flow source for calibration | **Archive the public Caltrans 5-min feed** from Day 1 on a **free cloud VM**; **LargeST** (2017–2021 flow, CC BY-NC 4.0) as fallback | PEMS-BAY is speed-only. The feed keeps only about 35 min of history, so every lost day is unrecoverable |
| D3 CCTV source | **Team-recorded clip** of a public road (Sri Lanka), manual ground-truth counts, raw video not published | Owned footage, quickest licensing; no plates or faces shown |
| D4 Detector licence | **RF-DETR (Nano/Small/Medium, Apache-2.0) + `supervision` (ByteTrack, line zones)**; **no AGPL dependencies** | Repo will be **public with a permissive licence** |
| D5 GPS | **UCI Porto taxi** (CC BY 4.0), bounded subset; separate "Porto" workspace | Verified licence and schema |
| D6 Six-node benchmark | Kept as the **protected fallback and the RQ1 core**; the network needs revision before freeze (completion rate showed no variance) | Pilot evidence |
| D7 Workspaces | Bay Area corridor · Six-node benchmark · Porto GPS · Sri Lanka CCTV clip. **Never merged** into one synchronized network. | `PROJECT_CONTEXT.md` §3, §6.1 |

**Non-goals:** unchanged from `PROJECT_CONTEXT.md` §4, plus: no Colombo calibration claim, no "live monitoring" claim (archived feed data is shown as recorded replay), no LSTM/GNN unless a strong baseline exists first.

## 6. Success criteria (measurable, evidence-based)

The team approves these at the Stage 01 gate. They define *what must be evidenced*, not which results must be achieved. Numerical accuracy goals from `PROJECT_CONTEXT.md` §7.1 remain **non-binding** until pilot and validation evidence exists.

| Module | Done means (verifiable) | Fallback if blocked |
|---|---|---|
| Six-node benchmark | Revised network frozen with a recorded rationale; 240/240 runs with status, seed, versions and raw outputs; re-running a seed reproduces its metrics exactly | Reduce seeds per scenario (document); never drop congested runs |
| Surrogate (RQ1) | Dummy, interpolation, LR and RF (XGBoost optional) scored on the untouched test demand levels; MAE/RMSE/R² per target and per closure group; measured cold/warm latency vs SUMO on the same machine | Report negative results; interpolation may win |
| OSM closures | Bounded corridor network; ≥5 eligible closable edges; normal vs closure run; a no-route case rejected with a clear message | SUMO-only estimates on OSM; ML stays on the benchmark |
| Forecasting (RQ2) | ≥5 corridor sensors; chronological 70/15/15; MAE/RMSE at +15/+30/+60 vs persistence on test; replay view labelled "recorded 2017" | Single sensor |
| Sensors | PEMS-BAY imported with manifest (interval, units in mph converted and labelled, missingness); archived feed parsed with a verified field layout | PEMS-BAY only |
| Calibration (RQ4) | Grid search over a few parameters on fit days; held-out days compared with uncalibrated (count MAE/RMSE, GEH, speed MAE) | LargeST 2017 flow; otherwise a labelled synthetic parameter-recovery demo plus an unmet real-data gate |
| CCTV (RQ3) | ≥1 own clip (2–5 min) processed end to end; two members count independently; per-direction/class count error; FPS on GPU and CPU | Fewer classes; single direction |
| GPS | Porto subset ingested; segment speeds and travel times aggregated; fixture trajectories hand-verified | Smaller subset |
| Product | Primary journey works UI → API → engines with real data; Playwright smoke test passes; documented install on a clean Windows **and** macOS machine; CI green | Fewer pages; no hosting |

## 7. Open questions

| # | Question | Owner | Needed by |
|---|---|---|---|
| Q1 | Assessment rubric and weighting | M01 → lecturer | Before PRD sign-off (Day 2) |
| Q2 | AI-assisted development policy and required disclosure | M01 → lecturer | Day 2 |
| Q3 | University guidance on filming public roads (ethics/consent) for the CCTV clip | M01 | Before recording |
| Q4 | Which free VM provider and who owns it; collector start time | M04 | **Day 1 morning** |
| Q5 | Final corridor: SR-87 vs US-101 segment (detour availability, OSM quality, sensor density) | M02 + M03 | Day 2 |
| Q6 | Each member's OS, RAM, GPU, free disk, Docker (1 macOS, 4 Windows; some NVIDIA) | All | Day 1 |

## 8. Stage 01 gate

The team approves §5, §6 and the fallbacks in the feasibility doc. A Codex review is recorded with accepted/rejected findings. Then Stage 02 (PRD) and Stage 03 (contracts) proceed. The feasibility spikes in the companion doc **do not wait** for this gate.
