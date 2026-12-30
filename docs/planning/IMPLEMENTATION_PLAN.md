# TrafficTwin AI — Implementation Plan (Stage 04)

**Status:** Approved by all five members on 21 Dec 2026 (verbal approval, recorded by Gayashan)  
**Prepared:** 21 Dec 2026 by Gayashan with Claude Code  
**Workload change 1 (agreed by all five members, reported by Gayashan on 24 Dec 2026):** Yasith compiles the report (TT-098); Lasal, Yasith and Pasindu each run one learning session (TT-095, TT-100, TT-101)  
**Workload change 2 (agreed by all five members, reported by Gayashan on 24 Dec 2026):** detector fine-tuning (TT-053) becomes a required task for Gayashan; Gayashan finishes CI (TT-014); Hesara prepares the release (TT-099)  
**Workload change 3 (agreed by all five members, reported by Gayashan on 24 Dec 2026; replaces the owners of organising tasks in changes 1 and 2):** Gayashan does all organising tasks with Claude Code, hours not counted; Gayashan builds the backend skeleton (TT-013) and compares more training settings (TT-053, 8 h to 10 h); Hesara runs the first vertical slice (TT-090); Yasith builds the Dataset Explorer page (TT-092)  
**Finish target:** everything below done by **20 Jan 2027**; 21–24 Jan rehearsal only; submission 25 Jan  
**Source of truth:** `docs/planning/backlog.json` (this file is generated from it). The team works from Jira project **TA** (TrafficTwin AI): https://gayashanindrasankha.atlassian.net/jira/software/projects/TA

## 1. Where we are and what changed

- Stage 01 is approved. Nothing has been built yet.
- The laptop feed collector stopped on 10 Dec, so the December calibration days were not captured locally. Decision D2 moves calibration and flow forecasting to LargeST historical data (TT-004, TT-005).
- Work is ordered in six phases by dependency. A phase does not wait for the whole team: start each task as soon as its dependencies are done.

## 2. Capacity check (honest)

| Member | Core hours | Per day over 30 days (21 Dec – 19 Jan) | Available per day (reported) |
|---|---:|---:|---|
| Gayashan | 45 | 1.5 h | 1–2 h, up to 2–3 h when necessary |
| Lasal | 44 | 1.5 h | Free the full day |
| Yasith | 39 | 1.3 h | 1–2 h, up to 2–3 h when necessary |
| Hesara | 39 | 1.3 h | 1–2 h, up to 2–3 h when necessary |
| Pasindu | 41 | 1.4 h | Free the full day |

Estimates are rough planning numbers, not measurements, and exclude about 2 h each for report sections and peer reviews. They also exclude the organising tasks marked "not counted" (TT-001, TT-002, TT-003, TT-095, TT-096, TT-097, TT-098, TT-099, TT-100, TT-101), which Gayashan does with Claude Code. Their time was estimated at 24 h before this change. **Every member needs about 1.5 hours every day, including holidays.** If someone falls behind, use the cut order in section 5 rather than skipping evaluation.

## 3. Phases

1. **Unblock and decide** — TT-001, TT-002, TT-003, TT-004, TT-005, TT-006, TT-007
2. **Foundations** — TT-010, TT-011, TT-012, TT-013, TT-014, TT-015, TT-016, TT-017
3. **Data and baselines** — TT-020, TT-021, TT-022, TT-023, TT-030, TT-031, TT-032, TT-040, TT-041, TT-050, TT-051, TT-060, TT-061, TT-062, TT-095
4. **Models and module features** — TT-024, TT-026, TT-027, TT-028, TT-033, TT-035, TT-042, TT-043, TT-044, TT-052, TT-053, TT-054, TT-063, TT-065, TT-090, TT-100
5. **Integration and evaluation** — TT-025, TT-034, TT-055, TT-064, TT-036, TT-091, TT-092, TT-093, TT-094, TT-096, TT-101
6. **Release** — TT-097, TT-098, TT-099

**Critical path:** TT-001 → TT-010/TT-011 → TT-013 + TT-015 → TT-021 → TT-090 (vertical slice) → module APIs and pages → TT-093 end-to-end tests → TT-097 claims check → TT-098 report → TT-099 release.

## 4. Task list

Priority: M = must, C = stretch (only after the owner's M tasks are done).

| ID | Jira | Phase | Owner | Task | Est (h) | Pri | Depends on | Req |
|---|---|---|---|---|---:|---|---|---|
| TT-001 | TA-10 | 1 | Gayashan | Approve the Stage 02-04 planning package | not counted | M | — | D1-D8 |
| TT-002 | TA-11 | 1 | Gayashan | Close Stage 01 conditions C5 and C6 | not counted | M | — | C5, C6 |
| TT-003 | TA-12 | 1 | Gayashan | Agree the code licence and add LICENSE | not counted | M | — | D4, NFR-6 |
| TT-004 | TA-13 | 1 | Hesara | Report collector status and archived days | 1 | M | — | C3, D2 |
| TT-005 | TA-14 | 1 | Hesara | Get LargeST Bay Area flow data and verify it | 3 | M | — | D2, RQ5, FR-CAL-1 |
| TT-006 | TA-15 | 1 | Gayashan | Check filming permission and record team clips | 3 | M | — | RQ3, FR-CV-1 |
| TT-007 | TA-16 | 1 | Lasal | Choose the corridor (SR-87 or US-101) with Yasith | 2 | M | — | D6, Q5 |
| TT-010 | TA-17 | 2 | Gayashan | Set up the repository, agent rules and branch protection | 4 | M | TT-001 | D7, NFR-1 |
| TT-011 | TA-18 | 2 | Hesara | Write the shared contracts (JSON Schemas and fixtures) | 4 | M | TT-001 | ARCH section 4 |
| TT-012 | TA-19 | 2 | Yasith | Build the ML protocol template and shared evaluation module | 5 | M | TT-010 | RQ1-RQ6, FR-PLT-2 |
| TT-013 | TA-20 | 2 | Gayashan | Build the backend skeleton (FastAPI, SQLite, jobs) | 6 | M | TT-010, TT-011 | FR-PLT-4, NFR-1 |
| TT-014 | TA-21 | 2 | Gayashan | Finish CI on GitHub Actions | 1 | M | TT-013, TT-015 | NFR-3 |
| TT-015 | TA-22 | 2 | Pasindu | Build the frontend shell | 6 | M | TT-010, TT-011 | FR-PLT-1, NFR-7 |
| TT-016 | TA-23 | 2 | Pasindu | Build shared map and chart components and the Playwright harness | 4 | M | TT-015 | FR-SIM-3, FR-FC-1 |
| TT-017 | TA-24 | 2 | Lasal | Fix the delay metric definitions and benchmark v2 design in the ML protocol | 3 | M | TT-012 | RQ1, H1/H2 |
| TT-020 | TA-26 | 3 | Lasal | Re-pilot the six-node network with the new metrics and freeze v1 | 3 | M | TT-017 | FR-SIM-1 |
| TT-021 | TA-27 | 3 | Lasal | Build the SUMO runner module | 4 | M | TT-011, TT-020 | FR-SIM-1, NFR-4 |
| TT-022 | TA-28 | 3 | Lasal | Generate benchmark v1 (240 runs) | 2 | M | TT-021 | RQ1 |
| TT-023 | TA-29 | 3 | Lasal | Generate benchmark v2 (Latin hypercube) | 4 | M | TT-021, TT-017 | RQ1 |
| TT-030 | TA-30 | 3 | Yasith | Prepare PEMS-BAY corridor data and splits | 4 | M | TT-007 | RQ2 |
| TT-031 | TA-31 | 3 | Yasith | Speed EDA | 3 | M | TT-030 | RQ2 |
| TT-032 | TA-32 | 3 | Yasith | Speed features and baselines on validation | 5 | M | TT-031, TT-012 | RQ2 |
| TT-040 | TA-33 | 3 | Hesara | Build the sensor ingestion adapter | 4 | M | TT-005, TT-011 | FR-SEN-1 |
| TT-041 | TA-34 | 3 | Hesara | Flow EDA and baselines (RQ5) | 4 | M | TT-040, TT-032 | RQ5 |
| TT-050 | TA-35 | 3 | Gayashan | Build the counting pipeline (RF-DETR + ByteTrack) | 6 | M | TT-006, TT-011 | FR-CV-1 |
| TT-051 | TA-36 | 3 | Gayashan | Manual ground-truth counts (test section by Hesara and Yasith) | 4 | M | TT-006 | RQ3, FR-CV-2 |
| TT-060 | TA-37 | 3 | Pasindu | Get the Porto taxi data and make a bounded subset | 3 | M | — | RQ6, FR-GPS-1 |
| TT-061 | TA-38 | 3 | Pasindu | Clean trajectories and build GPS features | 5 | M | TT-060 | FR-GPS-1 |
| TT-062 | TA-39 | 3 | Pasindu | GPS EDA and travel-time baselines | 4 | M | TT-061, TT-012 | RQ6 |
| TT-095 | TA-25 | 3 | Gayashan | Run learning session 1 (after data and baselines) | not counted | M | TT-022, TT-032, TT-041, TT-050, TT-051, TT-062 | Learning outcomes |
| TT-024 | TA-40 | 4 | Lasal | Train and tune surrogate models on v1 and v2 | 7 | M | TT-022, TT-023, TT-012 | RQ1, FR-SIM-2 |
| TT-026 | TA-41 | 4 | Lasal | Import the OSM corridor and support closures | 6 | M | TT-007, TT-021 | FR-SIM-3 |
| TT-027 | TA-42 | 4 | Lasal | Scenario API and Scenario Simulator / Comparison pages | 6 | M | TT-013, TT-016, TT-021, TT-024 | FR-SIM-1..4 |
| TT-028 | TA-43 | 4 | Lasal | Calibration protocol and runner hooks | 3 | M | TT-026 | FR-CAL-1 |
| TT-033 | TA-44 | 4 | Yasith | Train and tune direct RF/GBM speed models per horizon | 7 | M | TT-032 | RQ2 |
| TT-035 | TA-45 | 4 | Yasith | Forecasting API and Forecasting page (speed) | 5 | M | TT-013, TT-016, TT-033 | FR-FC-1 |
| TT-042 | TA-46 | 4 | Hesara | Train flow forecasting models and evaluate on test (RQ5) | 5 | M | TT-041 | RQ5 |
| TT-043 | TA-47 | 4 | Hesara | Calibration parameter search and evaluation | 6 | M | TT-028, TT-040 | FR-CAL-1 |
| TT-044 | TA-48 | 4 | Hesara | Sensor, flow forecast and calibration API and pages | 5 | M | TT-013, TT-016, TT-042, TT-043 | FR-FC-2, FR-SEN-1, FR-CAL-1 |
| TT-052 | TA-49 | 4 | Gayashan | Tune thresholds on validation and evaluate on the test clip | 4 | M | TT-050, TT-051 | RQ3, FR-CV-2 |
| TT-053 | TA-50 | 4 | Gayashan | Fine-tune RF-DETR on team-annotated frames | 10 | M | TT-052 | RQ3 |
| TT-054 | TA-51 | 4 | Gayashan | CV API and CCTV Analytics page | 5 | M | TT-013, TT-016, TT-050 | FR-CV-1, FR-CV-2 |
| TT-063 | TA-52 | 4 | Pasindu | Train and tune travel-time models | 6 | M | TT-062 | RQ6, FR-GPS-2 |
| TT-065 | TA-53 | 4 | Pasindu | GPS API and GPS page | 4 | M | TT-013, TT-016, TT-061, TT-063 | FR-GPS-1, FR-GPS-2 |
| TT-090 | TA-54 | 4 | Hesara | First vertical slice: UI -> API -> SUMO job | 3 | M | TT-013, TT-015, TT-021 | FR-PLT-4 |
| TT-100 | TA-68 | 4 | Gayashan | Run learning session 2 (after models) | not counted | M | TT-024, TT-033, TT-042, TT-052, TT-063 | Learning outcomes |
| TT-025 | TA-55 | 5 | Lasal | RQ1 test evaluation, speed benchmark and model card | 4 | M | TT-024 | RQ1, NFR-5 |
| TT-034 | TA-56 | 5 | Yasith | RQ2 test evaluation on both splits and model card | 4 | M | TT-033 | RQ2 |
| TT-036 | TA-59 | 5 | Yasith | Model Evaluation page | 3 | M | TT-012, TT-015 | FR-PLT-2 |
| TT-055 | TA-57 | 5 | Gayashan | RQ3 model card | 2 | M | TT-052, TT-053 | RQ3 |
| TT-064 | TA-58 | 5 | Pasindu | RQ6 test evaluation and model card | 3 | M | TT-063 | RQ6 |
| TT-091 | TA-60 | 5 | Pasindu | Dashboard and About pages | 2 | M | TT-015 | FR-PLT-1, FR-PLT-5 |
| TT-092 | TA-61 | 5 | Yasith | Dataset Explorer page | 3 | M | TT-015 | FR-PLT-3 |
| TT-093 | TA-62 | 5 | Pasindu | End-to-end tests of the main journeys | 4 | M | TT-027, TT-035, TT-054, TT-065 | NFR-3 |
| TT-094 | TA-63 | 5 | Hesara | Docker Compose deployment and security checks | 4 | M | TT-013, TT-015 | NFR-1, NFR-4 |
| TT-096 | TA-64 | 5 | Gayashan | Integration review and defect triage | not counted | M | TT-090 | All |
| TT-101 | TA-69 | 5 | Gayashan | Run learning session 3 (after test evaluations) | not counted | M | TT-025, TT-034, TT-042, TT-053, TT-064 | Learning outcomes |
| TT-097 | TA-65 | 6 | Gayashan | Release manifest and claims check | not counted | M | TT-025, TT-034, TT-042, TT-043, TT-052, TT-053, TT-064 | NFR-2 |
| TT-098 | TA-66 | 6 | Gayashan | Final report (each member writes their own sections) | not counted | M | TT-097 | Assignment |
| TT-099 | TA-67 | 6 | Gayashan | Screenshots, demo script, slides and v1.0.0 release | not counted | M | TT-093, TT-094, TT-097 | Assignment |

## 5. Cut order if time runs short

1. Stretch work (multiple closures, hosting).
2. Fewer annotated frames for fine-tuning (TT-053), benchmark v2 size (fewer samples), fewer corridor sensors (minimum 1), smaller GPS subset.
3. UI polish and extra report formats.
4. Never cut: real test evaluation against baselines for every experiment, honest labels, the release manifest.

## 6. Working rules

- One task = one branch = one pull request with tests and evidence; one human approval; CI green.
- Move the Jira issue to In Progress when you start and Done only when its "Done when" list is met.
- Blocked for more than a day: comment on the Jira issue and tell the team.
- Log AI help in `docs/AI_USE.md`; no AI co-author lines in commits.

## 7. Task details

### E1 — Planning and project setup (Gayashan)

Approve the planning package, close Stage 01 conditions, set up the repository, rules and team process.

#### TT-001 (TA-10) — Approve the Stage 02-04 planning package

Owner: Gayashan · Phase 1 · hours not counted · Priority M · Req: D1-D8 · Depends on: —

**Goal:** Get all five members to read and approve the PRD, architecture and implementation plan, including decisions D1-D8.

**Steps:**
1. Share the three documents and this Jira board with the team.
2. Hold a 30-minute call: walk through D1-D8, the task list and the capacity check.
3. Record changes requested, update the documents.
4. Each member signs the approval tables in PRD.md and ARCHITECTURE.md.
5. Merge the planning branch to main by pull request.

**Done when:**
- All five signatures recorded with dates.
- Planning documents merged to main.
- Any rejected decision recorded with the replacement decision.

#### TT-002 (TA-11) — Close Stage 01 conditions C5 and C6

Owner: Gayashan · Phase 1 · hours not counted · Priority M · Req: C5, C6 · Depends on: —

**Goal:** Collect the missing member details so the capacity plan is real.

**Steps:**
1. Get Pasindu's OS, CPU, RAM and daily hours.
2. Get Lasal's January hours.
3. Confirm Codex access for Yasith and Pasindu.
4. Get Pasindu's review date for the Stage 01 sign-off.
5. Update APPROVAL_RECORD.md.

**Done when:**
- APPROVAL_RECORD.md shows C5 and C6 closed.
- Capacity table updated with every member's real hours.

#### TT-003 (TA-12) — Agree the code licence and add LICENSE

Owner: Gayashan · Phase 1 · hours not counted · Priority M · Req: D4, NFR-6 · Depends on: —

**Goal:** Close open question Q9 with a permissive licence compatible with RF-DETR.

**Steps:**
1. Propose Apache-2.0 to the team; all five agree in writing (chat message is enough).
2. Add LICENSE file and licence section in README.
3. Record in docs/decisions/ADR-004.

**Done when:**
- LICENSE on main.
- Agreement recorded in APPROVAL_RECORD.md.

#### TT-010 (TA-17) — Set up the repository, agent rules and branch protection

Owner: Gayashan · Phase 2 · 4 h · Priority M · Req: D7, NFR-1 · Depends on: TT-001

**Goal:** Everyone can clone, install and run the starter tests the same way (Stage 05).

**Steps:**
1. Create the folder layout from ARCHITECTURE.md section 2 (only folders that get content).
2. Write AGENTS.md (shared rules for Codex and Claude Code: branches, tests, labels, no fabricated results, no AI co-author lines) and a short CLAUDE.md that points to it.
3. Add .env.example, .gitignore for data and artifacts, PR template with an evidence checklist.
4. Pin Python and Node versions; add pyproject.toml and frontend package.json placeholders owned by Hesara and Pasindu.
5. Turn on protection for main: PR, one approval, CI must pass.

**Done when:**
- Every member clones and runs `pytest` successfully (each confirms).
- main is protected.
- AGENTS.md and CLAUDE.md merged.

### E2 — Simulation and surrogate ML (RQ1) (Lasal)

SUMO runner, six-node benchmark v1 and v2, OSM corridor closures, surrogate regression models, scenario API and pages, calibration protocol.

#### TT-007 (TA-16) — Choose the corridor (SR-87 or US-101) with Yasith

Owner: Lasal · Phase 1 · 2 h · Priority M · Req: D6, Q5 · Depends on: —

**Goal:** One Bay Area corridor shared by speed forecasting, flow forecasting, calibration and OSM closures.

**Steps:**
1. With Yasith, list PEMS-BAY sensors and LargeST stations on each candidate.
2. Check in OSM that a parallel arterial gives a real detour for closures.
3. Pick the corridor with >=5 sensors and a usable detour; record the bounding box.
4. Record in docs/decisions/ADR-006-corridor.md.

**Done when:**
- Corridor, bounding box and sensor IDs recorded.
- Yasith and Hesara confirm the sensor list.

#### TT-017 (TA-24) — Fix the delay metric definitions and benchmark v2 design in the ML protocol

Owner: Lasal · Phase 2 · 3 h · Priority M · Req: RQ1, H1/H2 · Depends on: TT-012

**Goal:** Close review findings H1/H2 before generating data.

**Steps:**
1. With Yasith, write the RQ1 section of ML_PROTOCOL.md: entry_wait_s, total_delay_s, total_journey_time_s, completion_rate definitions (PROJECT_CONTEXT section 7.1).
2. Define v1 splits by demand level and the v2 design: 4-5 factors, ranges, Latin hypercube size, held-out region, seed-noise floor method.
3. Set goals relative to baselines and seed noise.

**Done when:**
- RQ1 protocol §9.1 merged in PR #14. Yasith reviewed the draft and Gayashan reviewed and approved the final version.
- Finding H1/H2 marked closed in APPROVAL_RECORD.md.

#### TT-020 (TA-26) — Re-pilot the six-node network with the new metrics and freeze v1

Owner: Lasal · Phase 3 · 3 h · Priority M · Req: FR-SIM-1 · Depends on: TT-017

**Goal:** A benchmark whose outcomes vary meaningfully and whose metrics match the protocol.

**Steps:**
1. Add departDelay (entry wait) and --tripinfo-output.write-unfinished to the pilot.
2. Run the 12 pilot runs; check entry wait, completion, teleports.
3. If outcomes are flat, revise speeds/lanes; document the final network.
4. Freeze v1 config with a version tag.

**Done when:**
- Pilot CSV with the new metrics committed in results.
- v1 network/config frozen and documented.

#### TT-021 (TA-27) — Build the SUMO runner module

Owner: Lasal · Phase 3 · 4 h · Priority M · Req: FR-SIM-1, NFR-4 · Depends on: TT-011, TT-020

**Goal:** One function turns a ScenarioSpec into a SimulationResult, used by datasets, API and calibration.

**Steps:**
1. simulation/runner.py: build route/closure files, run SUMO via argument list in a temp dir, time limit.
2. simulation/metrics.py: parse tripinfo into the SimulationResult fields.
3. Store raw outputs and logs per run; run_status for failures vs congestion.
4. Unit tests on the six-node network (closure really blocks A->B).

**Done when:**
- Runner merged with tests; result validates against the contract.
- Same seed gives identical results.

#### TT-022 (TA-28) — Generate benchmark v1 (240 runs)

Owner: Lasal · Phase 3 · 2 h · Priority M · Req: RQ1 · Depends on: TT-021

**Goal:** The guaranteed fallback dataset for RQ1.

**Steps:**
1. 12 demand levels x 2 closure states x 10 seeds.
2. Write runs Parquet/CSV with the run schema and the split column (train/val/test by demand level).
3. Write the dataset manifest; check counts per split.

**Done when:**
- 240 rows, no failed runs (or failures explained).
- Manifest committed; dataset stored in artifacts or data dir.

#### TT-023 (TA-29) — Generate benchmark v2 (Latin hypercube)

Owner: Lasal · Phase 3 · 4 h · Priority M · Req: RQ1 · Depends on: TT-021, TT-017

**Goal:** A richer dataset where ML can beat simple baselines.

**Steps:**
1. Generate the factor samples from the protocol design.
2. Run with several seeds per point; compute the seed-noise floor.
3. Hold out the agreed region of factor space for test.
4. Manifest and summary plots.

**Done when:**
- v2 dataset and manifest committed.
- Seed-noise floor reported per target.

#### TT-024 (TA-40) — Train and tune surrogate models on v1 and v2

Owner: Lasal · Phase 4 · 7 h · Priority M · Req: RQ1, FR-SIM-2 · Depends on: TT-022, TT-023, TT-012

**Goal:** Models that estimate scenario outcomes, compared fairly with baselines.

**Steps:**
1. Baselines: dummy, per-closure constant, piecewise interpolation.
2. Linear Regression (with demand x closure), Random Forest, optional XGBoost.
3. Tune on validation only; one model per target or justified multi-output.
4. Save artifacts with model card fields (feature schema, network version, supported domain).

**Done when:**
- Validation results table for every model and target.
- Chosen models saved with manifests.

#### TT-025 (TA-55) — RQ1 test evaluation, speed benchmark and model card

Owner: Lasal · Phase 5 · 4 h · Priority M · Req: RQ1, NFR-5 · Depends on: TT-024

**Goal:** Final, honest RQ1 results.

**Steps:**
1. Evaluate once on test: MAE/RMSE/R2 per target and closure group, vs seed noise.
2. Residual and predicted-vs-actual plots.
3. Measure warm inference time and SUMO run time on the same machine.
4. Write the RQ1 model card and EvaluationArtifact.

**Done when:**
- EvaluationArtifact committed and shown on Model Evaluation.
- Model card with limitations.

#### TT-026 (TA-41) — Import the OSM corridor and support closures

Owner: Lasal · Phase 4 · 6 h · Priority M · Req: FR-SIM-3 · Depends on: TT-007, TT-021

**Goal:** Close real roads on the corridor network.

**Steps:**
1. Export the corridor bounding box from OSM; netconvert to SUMO with documented options.
2. Check connectivity and that a detour exists; choose >=5 eligible closure edges or edge groups.
3. Demand: routes between corridor ends (later scaled by calibration).
4. NetworkSpec with GeoJSON keeping SUMO edge IDs.
5. Normal and closure runs through the runner; tests for refused invalid closures.

**Done when:**
- Corridor NetworkSpec served by /networks.
- >=5 closures each produce a valid closure run.

#### TT-027 (TA-42) — Scenario API and Scenario Simulator / Comparison pages

Owner: Lasal · Phase 4 · 6 h · Priority M · Req: FR-SIM-1..4 · Depends on: TT-013, TT-016, TT-021, TT-024

**Goal:** Users run scenarios and compare normal vs closure in the app.

**Steps:**
1. Routes /networks, /simulations, /simulations/{run_id}, /predictions/scenario.
2. Simulator page: network choice, demand, closure selection on map, run job, ML estimate button (benchmark only).
3. Comparison page: same demand and seed, metrics with units, detour usage, labels.
4. Contract and integration tests.

**Done when:**
- Scenario journey works end to end in the browser.
- Playwright test for run + compare.

#### TT-028 (TA-43) — Calibration protocol and runner hooks

Owner: Lasal · Phase 4 · 3 h · Priority M · Req: FR-CAL-1 · Depends on: TT-026

**Goal:** Give Hesara a clean interface to fit the corridor simulation.

**Steps:**
1. Write the calibration section of ML_PROTOCOL.md: parameters (demand multiplier per hour, route split), sensor-to-edge mapping, fit vs hold-out, GEH on hourly flows, what is fitted vs evaluated.
2. Runner accepts the parameters and outputs edge counts at mapped detectors.
3. Test that changing the multiplier changes counts as expected.

**Done when:**
- Protocol reviewed by Hesara; runner hooks merged with tests.

### E3 — Speed forecasting (RQ2) (Yasith)

PEMS-BAY corridor sensors, EDA, features, baselines, direct RF/GBM per horizon, shared evaluation module, forecasting API and page.

#### TT-012 (TA-19) — Build the ML protocol template and shared evaluation module

Owner: Yasith · Phase 2 · 5 h · Priority M · Req: RQ1-RQ6, FR-PLT-2 · Depends on: TT-010

**Goal:** All five experiments are evaluated the same way and produce EvaluationArtifact files.

**Steps:**
1. Write docs/research/ML_PROTOCOL.md: template sections (question, data, split, leakage checks, baselines, models, tuning, metrics, error analysis, limitations).
2. Implement ml/common/evaluation.py: MAE, RMSE, R2, per-group metrics, baseline comparison table, predicted-vs-actual and residual plots.
3. Function to write an EvaluationArtifact JSON that validates against contracts/.
4. Unit tests with hand-computed values.

**Done when:**
- Module merged with tests passing.
- Each member has read the template (confirm in chat).

#### TT-030 (TA-30) — Prepare PEMS-BAY corridor data and splits

Owner: Yasith · Phase 3 · 4 h · Priority M · Req: RQ2 · Depends on: TT-007

**Goal:** Clean speed series for >=5 corridor sensors with both split schemes.

**Steps:**
1. Extract the corridor sensors; check interval and missing values (zeros used as missing in PEMS-BAY).
2. Create the chronological 70/15/15 split and the standard 70/10/20 split.
3. Write the manifest and a small fixture sample for tests.

**Done when:**
- Prepared data and manifest; split boundaries recorded.
- Missingness table per sensor.

#### TT-031 (TA-31) — Speed EDA

Owner: Yasith · Phase 3 · 3 h · Priority M · Req: RQ2 · Depends on: TT-030

**Goal:** Understand daily and weekly patterns before modelling.

**Steps:**
1. Plots: daily profile, weekday vs weekend, sensor correlation, peak periods.
2. Note anomalies and gaps.
3. Summarise findings in the RQ2 protocol section.

**Done when:**
- EDA notebook and figures committed; findings written.

#### TT-032 (TA-32) — Speed features and baselines on validation

Owner: Yasith · Phase 3 · 5 h · Priority M · Req: RQ2 · Depends on: TT-031, TT-012

**Goal:** Feature pipeline and the baselines every model must beat.

**Steps:**
1. Features fitted on train only: lags, rolling means of the past, hour and weekday encoding.
2. Horizons +3, +6, +12 steps (5-minute data).
3. Persistence and seasonal (same time last week) baselines.
4. Score on validation with the shared module.

**Done when:**
- Feature code with leakage tests (no future values).
- Validation table: baselines for 3 horizons and >=5 sensors.

#### TT-033 (TA-44) — Train and tune direct RF/GBM speed models per horizon

Owner: Yasith · Phase 4 · 7 h · Priority M · Req: RQ2 · Depends on: TT-032

**Goal:** Forecast models compared with persistence and seasonal baselines.

**Steps:**
1. One model per horizon (direct strategy), RF and gradient boosting.
2. Tune on validation only; record search space.
3. Save artifacts with feature schema and supported sensors.

**Done when:**
- Validation table: models vs baselines, 3 horizons, >=5 sensors.
- Artifacts and manifests saved.

#### TT-034 (TA-56) — RQ2 test evaluation on both splits and model card

Owner: Yasith · Phase 5 · 4 h · Priority M · Req: RQ2 · Depends on: TT-033

**Goal:** Final RQ2 results comparable with published work.

**Steps:**
1. Evaluate once on the 70/15/15 test and the standard 70/10/20 test.
2. Error analysis: by horizon, sensor, peak vs off-peak, near missing data.
3. Model card and EvaluationArtifact.

**Done when:**
- EvaluationArtifact committed; model card with limitations.

#### TT-035 (TA-45) — Forecasting API and Forecasting page (speed)

Owner: Yasith · Phase 4 · 5 h · Priority M · Req: FR-FC-1 · Depends on: TT-013, TT-016, TT-033

**Goal:** Users see replayed speed forecasts in the app.

**Steps:**
1. POST /forecasts for metric=speed: load model, build features at origin, return 3 horizons and history.
2. Refuse origins outside the test period.
3. Forecasting page: sensor picker on map, origin picker, chart, model and data labels.
4. Tests (contract + one Playwright check).

**Done when:**
- Speed forecast journey works end to end.

#### TT-036 (TA-59) — Model Evaluation page

Owner: Yasith · Phase 5 · 3 h · Priority M · Req: FR-PLT-2 · Depends on: TT-012, TT-015

**Goal:** One page that shows every experiment's results against its baselines.

**Steps:**
1. GET /evaluations reads all EvaluationArtifact files.
2. Page: per RQ a baseline-vs-model table, per-horizon or per-group metrics, predicted-vs-actual and residual plots, limitations.
3. Test with fixture artifacts (labelled synthetic) and then with the real ones.

**Done when:**
- All existing EvaluationArtifacts appear correctly; Playwright check.

### E4 — Sensors, flow forecasting and calibration (RQ5) (Hesara)

LargeST data, sensor ingestion, flow forecasting, calibration search on the SUMO corridor, sensor and calibration API and pages.

#### TT-004 (TA-13) — Report collector status and archived days

Owner: Hesara · Phase 1 · 1 h · Priority M · Req: C3, D2 · Depends on: —

**Goal:** Find out whether any complete days of the live Caltrans feed exist, because the laptop collector stopped on 10 Dec.

**Steps:**
1. Check the cloud VM and backup collector: were they ever running?
2. List archived days and their completeness (share of 5-minute intervals present).
3. Post the result to the team and record it in FEASIBILITY_AND_DATA.md.
4. Decide with Gayashan: keep the collector running (optional extra data) or stop it.

**Done when:**
- Written list of complete days (may be empty).
- Condition C3 closed or replaced by decision D2.

#### TT-005 (TA-14) — Get LargeST Bay Area flow data and verify it

Owner: Hesara · Phase 1 · 3 h · Priority M · Req: D2, RQ5, FR-CAL-1 · Depends on: —

**Goal:** Obtain the historical flow dataset that replaces the missing December feed days for flow forecasting and calibration.

**Steps:**
1. Download LargeST (or only the GBA / Bay Area subset and metadata).
2. Check licence and citation requirements.
3. Confirm interval (5 min), units (vehicles per interval), station metadata (lat/lon, freeway, direction).
4. Confirm column meanings against an official PeMS or LargeST source (closes review finding H3).
5. Write data/manifests/largest.json (DatasetManifest).

**Done when:**
- Data on disk outside the repo; manifest committed.
- Column meanings cited from an official source.
- List of stations on the chosen corridor (with TT-007).

#### TT-040 (TA-33) — Build the sensor ingestion adapter

Owner: Hesara · Phase 3 · 4 h · Priority M · Req: FR-SEN-1 · Depends on: TT-005, TT-011

**Goal:** Turn LargeST (and PEMS-BAY) records into Observation rows with quality flags.

**Steps:**
1. ingestion/sensors: read source files, map to Observation, UTC timestamps.
2. Remove duplicates, align 5-minute intervals, mark missing intervals (never zero-fill).
3. Quality flags and a completeness report per station.
4. Fixture tests.

**Done when:**
- Adapter merged with tests; corridor observations written to Parquet.
- Completeness report for corridor stations.

#### TT-041 (TA-34) — Flow EDA and baselines (RQ5)

Owner: Hesara · Phase 3 · 4 h · Priority M · Req: RQ5 · Depends on: TT-040, TT-032

**Goal:** Understand corridor flow and set the baselines.

**Steps:**
1. Pick the time period and corridor stations; write the RQ5 protocol section with a chronological split.
2. EDA: daily flow profile, weekday effect, gaps.
3. Persistence and historical-mean baselines on validation using Yasith's shared feature and evaluation code.

**Done when:**
- RQ5 protocol section reviewed by Yasith.
- Validation baseline table for 3 horizons.

#### TT-042 (TA-46) — Train flow forecasting models and evaluate on test (RQ5)

Owner: Hesara · Phase 4 · 5 h · Priority M · Req: RQ5 · Depends on: TT-041

**Goal:** Final RQ5 results.

**Steps:**
1. Direct RF/GBM per horizon using shared code; tune on validation.
2. Evaluate once on test; error analysis by station and horizon.
3. Model card and EvaluationArtifact.

**Done when:**
- EvaluationArtifact and model card committed.

#### TT-043 (TA-47) — Calibration parameter search and evaluation

Owner: Hesara · Phase 4 · 6 h · Priority M · Req: FR-CAL-1 · Depends on: TT-028, TT-040

**Goal:** Fit the corridor simulation to observed LargeST counts and test on held-out days.

**Steps:**
1. First a synthetic recovery test: known multiplier -> can the search recover it? (label synthetic).
2. Map corridor stations to edges; choose fit days and held-out days (weekdays, no holidays).
3. Grid search over the parameters; keep all candidate scores and seeds.
4. Compare uncalibrated vs calibrated on held-out days: count MAE/RMSE, GEH on hourly flows.
5. Write CalibrationResult and a short report.

**Done when:**
- CalibrationResult JSON and report committed.
- Synthetic and real results clearly separated.

#### TT-044 (TA-48) — Sensor, flow forecast and calibration API and pages

Owner: Hesara · Phase 4 · 5 h · Priority M · Req: FR-FC-2, FR-SEN-1, FR-CAL-1 · Depends on: TT-013, TT-016, TT-042, TT-043

**Goal:** Sensors tab, flow forecast tab and SUMO & Calibration page in the app.

**Steps:**
1. Routes /observations, /forecasts (metric=flow), /calibrations/{id}.
2. Sensors tab: series with gaps and quality flags.
3. Flow tab on the Forecasting page.
4. SUMO & Calibration page: mapping on map, uncalibrated vs calibrated charts.
5. Tests.

**Done when:**
- All three views work end to end with real data.

### E5 — CCTV vehicle counting (RQ3) (Gayashan)

Team clips, manual ground truth, RF-DETR + ByteTrack counting, threshold tuning, fine-tuning, CV API and page.

#### TT-006 (TA-15) — Check filming permission and record team clips

Owner: Gayashan · Phase 1 · 3 h · Priority M · Req: RQ3, FR-CV-1 · Depends on: —

**Goal:** Have lawful, team-owned road video for counting (closes Q3).

**Steps:**
1. Check rules for filming a public road from a public place in Sri Lanka; record the source.
2. Pick a safe spot with a clear two-direction view, no faces or plates close up.
3. Record 2 clips in 1080p or higher (filmed 28 Dec 2026, handheld, one morning). Changed from 3 clips on a stand by team agreement, 30 Dec 2026.
4. Store raw clips outside the repo; write a clip manifest (place, time, length, resolution).

**Done when:**
- Permission note recorded.
- 2 clips stored with manifest (changed from 3 by team agreement, 29 Dec 2026).
- Clip split decided: validation and test are separate sections of one clip with a 15 s gap.

**Change on 29 Dec 2026 (agreed by all members, reported by Gayashan):** two clips were recorded. Validation and test are separate sections of the longer clip with a 15 s gap, as `ML_PROTOCOL.md` allows. See `data/manifests/team-cctv.md`.

#### TT-050 (TA-35) — Build the counting pipeline (RF-DETR + ByteTrack)

Owner: Gayashan · Phase 3 · 6 h · Priority M · Req: FR-CV-1 · Depends on: TT-006, TT-011

**Goal:** Per-direction, per-class vehicle counts with an annotated replay.

**Steps:**
1. Install rfdetr (no [plus]) and supervision; pin versions.
2. Detect -> track (ByteTrack) -> count line crossings once per track, by direction.
3. Class mapping from COCO to car / motorcycle / bus / truck / other (note three-wheeler confusion).
4. Write counts per interval, FPS, annotated video; config file for line zones and thresholds.
5. Tests with a short fixture clip or synthetic detections.

**Done when:**
- Pipeline runs on a team clip and outputs a VideoAnalysis JSON.
- FPS measured on Gayashan's laptop.

#### TT-051 (TA-36) — Manual ground-truth counts (test section by Hesara and Yasith)

Owner: Gayashan · Phase 3 · 4 h · Priority M · Req: RQ3, FR-CV-2 · Depends on: TT-006

**Goal:** Honest labels to evaluate counting.

**Steps:**
1. Write a counting protocol (what counts as a crossing, classes, intervals of 15 seconds because the test section is 2 minutes).
2. Gayashan counts the validation section; Hesara and Yasith count the test section independently (counters changed on 29 Dec 2026).
3. Compare the two counters and resolve differences; record agreement.

**Done when:**
- Count CSVs for validation and test clips.
- Inter-counter agreement reported.

#### TT-052 (TA-49) — Tune thresholds on validation and evaluate on the test clip

Owner: Gayashan · Phase 4 · 4 h · Priority M · Req: RQ3, FR-CV-2 · Depends on: TT-050, TT-051

**Goal:** Final RQ3 results for the pretrained and tuned detector.

**Steps:**
1. Grid over confidence threshold and line-zone settings on the validation clip.
2. Evaluate default vs tuned once on the test clip: count MAE per direction and class, relative error, FPS.
3. Error analysis: occlusion, three-wheelers, night/day.

**Done when:**
- Results table and EvaluationArtifact committed.

#### TT-053 (TA-50) — Fine-tune RF-DETR on team-annotated frames

Owner: Gayashan · Phase 4 · 10 h · Priority M · Req: RQ3 · Depends on: TT-052

**Goal:** Train the detector on our own frames and check whether counts improve.

**Steps:**
1. Annotate sampled frames (incl. three-wheeler) with an open-source tool; split by clip and never use frames from the test clip.
2. Fine-tune the smallest RF-DETR size on the RTX 4050 6 GB.
3. Compare at least three training settings (for example learning rate, augmentation, number of labelled frames) on the validation clip only; log the settings, seed and result of every run.
4. Compare with the tuned pretrained model on the same test clip.

**Done when:**
- Comparison added to RQ3 results, or a written note why it was stopped.
- Every training run logged with its settings, seed and validation result, or a note why training was stopped.

#### TT-054 (TA-51) — CV API and CCTV Analytics page

Owner: Gayashan · Phase 4 · 5 h · Priority M · Req: FR-CV-1, FR-CV-2 · Depends on: TT-013, TT-016, TT-050

**Goal:** Users run counting on an approved clip and see results.

**Steps:**
1. POST /video/analyses starts a job; GET returns VideoAnalysis.
2. Upload limits and approved-clip list.
3. Page: video with overlay replay, counts by interval/direction/class, accuracy vs manual counts.
4. Tests.

**Done when:**
- CCTV journey works end to end; Playwright check.

#### TT-055 (TA-57) — RQ3 model card

Owner: Gayashan · Phase 5 · 2 h · Priority M · Req: RQ3 · Depends on: TT-052, TT-053

**Goal:** Document the CV method and its limits.

**Steps:**
1. Model card: model, licence, thresholds, data, metrics, limitations (no speed estimate, no plates/faces).

**Done when:**
- Model card committed and linked on Model Evaluation.

### E6 — GPS travel-time prediction (RQ6) (Pasindu)

Porto taxi subset, trajectory cleaning, features, travel-time regression, GPS API and page.

#### TT-060 (TA-37) — Get the Porto taxi data and make a bounded subset

Owner: Pasindu · Phase 3 · 3 h · Priority M · Req: RQ6, FR-GPS-1 · Depends on: —

**Goal:** A manageable, documented subset for GPS work.

**Steps:**
1. Download the UCI Porto dataset (CC BY 4.0) outside the repo.
2. Choose a subset (for example 2-3 months), drop MISSING_DATA trips.
3. Write the manifest and a small fixture sample.

**Done when:**
- Subset and manifest; row counts recorded.

#### TT-061 (TA-38) — Clean trajectories and build GPS features

Owner: Pasindu · Phase 3 · 5 h · Priority M · Req: FR-GPS-1 · Depends on: TT-060

**Goal:** Valid trips with reliable distance, duration and speed.

**Steps:**
1. Parse POLYLINE; duration = (points - 1) x 15 s.
2. Haversine segment distance; flag impossible speeds and jumps; drop or repair with rules.
3. Features known at trip start: origin cell, hour, weekday, call type, taxi stand.
4. Aggregates by cell and hour for the map.
5. Unit tests with hand-calculated fixture trajectories.

**Done when:**
- Cleaning and features merged with tests passing.
- Cleaning report: trips kept and removed by reason.

#### TT-062 (TA-39) — GPS EDA and travel-time baselines

Owner: Pasindu · Phase 3 · 4 h · Priority M · Req: RQ6 · Depends on: TT-061, TT-012

**Goal:** Understand trips and set baselines.

**Steps:**
1. EDA: duration and distance distributions, time-of-day effect, outliers.
2. Chronological split; write the RQ6 protocol section.
3. Baselines: mean by hour; distance divided by median speed (only where distance is known at start - state it).
4. Score on validation.

**Done when:**
- RQ6 protocol reviewed by Lasal.
- Validation baseline table.

#### TT-063 (TA-52) — Train and tune travel-time models

Owner: Pasindu · Phase 4 · 6 h · Priority M · Req: RQ6, FR-GPS-2 · Depends on: TT-062

**Goal:** Models that beat the GPS baselines where possible.

**Steps:**
1. Linear Regression, Random Forest or gradient boosting.
2. Tune on validation only.
3. Save artifacts with feature schema.

**Done when:**
- Validation table vs baselines; artifacts saved.

#### TT-064 (TA-58) — RQ6 test evaluation and model card

Owner: Pasindu · Phase 5 · 3 h · Priority M · Req: RQ6 · Depends on: TT-063

**Goal:** Final RQ6 results.

**Steps:**
1. Evaluate once on test; error by trip length and time of day.
2. Model card and EvaluationArtifact.

**Done when:**
- EvaluationArtifact and model card committed.

#### TT-065 (TA-53) — GPS API and GPS page

Owner: Pasindu · Phase 4 · 4 h · Priority M · Req: FR-GPS-1, FR-GPS-2 · Depends on: TT-013, TT-016, TT-061, TT-063

**Goal:** Aggregate speeds on a map and a travel-time estimate in the app.

**Steps:**
1. GET /gps/aggregates, POST /gps/predictions.
2. GPS tab: speed by cell and hour on the map (aggregates only), prediction form.
3. Tests.

**Done when:**
- GPS journey works end to end.

### E7 — Backend platform (Hesara)

Contracts, FastAPI skeleton, jobs, persistence, CI, Docker deployment, security checks.

#### TT-011 (TA-18) — Write the shared contracts (JSON Schemas and fixtures)

Owner: Hesara · Phase 2 · 4 h · Priority M · Req: ARCH section 4 · Depends on: TT-001

**Goal:** Freeze data shapes before parallel work starts.

**Steps:**
1. Write JSON Schemas in contracts/ for every contract in ARCHITECTURE.md section 4.
2. Add one valid example fixture per schema.
3. Add a pytest that validates all fixtures.
4. Each contract owner reviews and approves their schemas in the PR.

**Done when:**
- contracts/ merged with schemas, fixtures and a passing test.
- Owners' approvals visible on the PR.

#### TT-013 (TA-20) — Build the backend skeleton (FastAPI, SQLite, jobs)

Owner: Gayashan · Phase 2 · 6 h · Priority M · Req: FR-PLT-4, NFR-1 · Depends on: TT-010, TT-011

**Goal:** A running API that every module plugs its routes into.

**Steps:**
1. FastAPI app with settings from .env, /api/v1/health, common error shape.
2. SQLite via SQLModel or sqlite3: jobs table, runs table.
3. Background job runner (thread pool, max 2) storing JobStatus; GET /jobs/{id}.
4. Artifact store helper (read manifests and EvaluationArtifacts from artifacts/).
5. Router stubs per module so owners can fill them.
6. Dockerfile for the API and pytest tests for health and jobs.

**Done when:**
- `docker compose up api` serves /health.
- A dummy job goes queued -> running -> succeeded in a test.
- Responses validate against contracts.

#### TT-014 (TA-21) — Finish CI on GitHub Actions

Owner: Gayashan · Phase 2 · 1 h · Priority M · Req: NFR-3 · Depends on: TT-013, TT-015

**Goal:** Every pull request is checked automatically.

**Steps:**
1. Already done in TT-010: ruff and pytest run on every pull request, and that check is required on main.
2. Add a frontend job: install, lint, build.
3. Mark SUMO-dependent tests to skip when SUMO is missing.
4. Make the frontend job a required check on main.

**Done when:**
- Python and frontend checks run on every PR and are required for merge.

#### TT-094 (TA-63) — Docker Compose deployment and security checks

Owner: Hesara · Phase 5 · 4 h · Priority M · Req: NFR-1, NFR-4 · Depends on: TT-013, TT-015

**Goal:** One command starts the product on a clean machine, safely.

**Steps:**
1. docker-compose.yml for api and web with volumes for artifacts and data.
2. Test on a second member's machine from a clean clone.
3. Security checks: upload limits, subprocess argument lists, no secrets in git (scan), error messages do not leak paths.

**Done when:**
- Clean-machine run recorded.
- Security checklist completed in docs/testing.

### E8 — Frontend platform (Pasindu)

Next.js shell, shared map and chart components, dashboard, evaluation, dataset explorer and about pages, end-to-end tests.

#### TT-015 (TA-22) — Build the frontend shell

Owner: Pasindu · Phase 2 · 6 h · Priority M · Req: FR-PLT-1, NFR-7 · Depends on: TT-010, TT-011

**Goal:** A Next.js app with navigation to every page, so owners only build their page content.

**Steps:**
1. Next.js + TypeScript + Tailwind + shadcn/ui, navy/blue theme.
2. Layout with navigation for the 9 pages from ARCHITECTURE.md section 6 (empty pages say 'not built yet', no fake numbers).
3. Typed API client from the contracts.
4. Shared components: data-label badge (observed/simulated/ml_estimate/forecast_replay/synthetic), loading, error, empty states, job status poller.
5. Dockerfile for the web app.

**Done when:**
- `docker compose up` shows the shell talking to /health.
- Label badge and job poller components documented with an example.

#### TT-016 (TA-23) — Build shared map and chart components and the Playwright harness

Owner: Pasindu · Phase 2 · 4 h · Priority M · Req: FR-SIM-3, FR-FC-1 · Depends on: TT-015

**Goal:** Reusable map and chart pieces used by every page.

**Steps:**
1. MapLibre map that draws GeoJSON edges, highlights and selects edges by ID, shows OSM attribution.
2. Recharts time-series (history + forecast with different styles), comparison bars with units, scatter for predicted vs actual.
3. Playwright set up with one smoke test that opens the shell.
4. Short usage notes for other members.

**Done when:**
- Components merged with a demo page using fixture data (labelled synthetic).
- Playwright smoke test runs in CI.

#### TT-091 (TA-60) — Dashboard and About pages

Owner: Pasindu · Phase 5 · 2 h · Priority M · Req: FR-PLT-1, FR-PLT-5 · Depends on: TT-015

**Goal:** The pages that tie the product together.

**Steps:**
1. Dashboard: module cards with source, period, label and links to each page.
2. About: method, architecture, team contributions, limitations, links to model cards.

**Done when:**
- Dashboard shows only real data status; About links every model card.

#### TT-092 (TA-61) — Dataset Explorer page

Owner: Yasith · Phase 5 · 3 h · Priority M · Req: FR-PLT-3 · Depends on: TT-015

**Goal:** Every dataset is visible with its manifest.

**Steps:**
1. GET /datasets list and detail.
2. Page: manifest fields, split counts, sample rows.

**Done when:**
- All manifests listed.

#### TT-093 (TA-62) — End-to-end tests of the main journeys

Owner: Pasindu · Phase 5 · 4 h · Priority M · Req: NFR-3 · Depends on: TT-027, TT-035, TT-054, TT-065

**Goal:** Automatic proof that the product works.

**Steps:**
1. Playwright: scenario run and compare; speed and flow forecast; CCTV result; GPS map; evaluation page.
2. Run in CI where possible (SUMO-heavy tests locally, record results).

**Done when:**
- E2E suite passes; results saved in docs/testing.

### E9 — Integration, evaluation and release (Gayashan)

Vertical slice, integration reviews, learning sessions, claims verification, report, presentation and final release by 20 Jan.

#### TT-090 (TA-54) — First vertical slice: UI -> API -> SUMO job

Owner: Hesara · Phase 4 · 3 h · Priority M · Req: FR-PLT-4 · Depends on: TT-013, TT-015, TT-021

**Goal:** Prove the full path early, before every module builds on it.

**Steps:**
1. Run a six-node scenario from the shell page through /simulations to a finished JobStatus and result.
2. Fix integration gaps with Gayashan, Pasindu and Lasal.
3. Write the integration notes in docs/testing.

**Done when:**
- Slice demonstrated and recorded (screen recording or Playwright run).

#### TT-095 (TA-25) — Run learning session 1 (after data and baselines)

Owner: Gayashan · Phase 3 · hours not counted · Priority M · Req: Learning outcomes · Depends on: TT-022, TT-032, TT-041, TT-050, TT-051, TT-062

**Goal:** Every member can explain every method at the viva.

**Steps:**
1. Agree a time with all five members once data and baselines are ready.
2. Run a 45-minute session: each member shows their data and baseline.
3. Write short notes: questions asked and anything someone could not explain.

**Done when:**
- Session 1 held with all five members and notes shared.

#### TT-100 (TA-68) — Run learning session 2 (after models)

Owner: Gayashan · Phase 4 · hours not counted · Priority M · Req: Learning outcomes · Depends on: TT-024, TT-033, TT-042, TT-052, TT-063

**Goal:** Every member can explain every method at the viva.

**Steps:**
1. Agree a time with all five members once models are ready.
2. Run a 45-minute session: each member shows their model and validation results.
3. Write short notes: questions asked and anything someone could not explain.

**Done when:**
- Session 2 held with all five members and notes shared.

#### TT-101 (TA-69) — Run learning session 3 (after test evaluations)

Owner: Gayashan · Phase 5 · hours not counted · Priority M · Req: Learning outcomes · Depends on: TT-025, TT-034, TT-042, TT-053, TT-064

**Goal:** Every member can explain every method at the viva.

**Steps:**
1. Agree a time with all five members once test evaluations are ready.
2. Run a 45-minute session: each member shows their test results and error analysis.
3. Write short notes: questions asked and anything someone could not explain.

**Done when:**
- Session 3 held with all five members and notes shared.

#### TT-096 (TA-64) — Integration review and defect triage

Owner: Gayashan · Phase 5 · hours not counted · Priority M · Req: All · Depends on: TT-090

**Goal:** All modules work together in one build.

**Steps:**
1. Run every journey on main; log defects in Jira with owners.
2. Run peer ML reviews: Gayashan->Lasal, Lasal->Pasindu, Pasindu->Gayashan, Yasith<->Hesara.
3. Decide what is cut (stretch only) and record it.

**Done when:**
- No open release-blocking defects.
- Peer review notes recorded.

#### TT-097 (TA-65) — Release manifest and claims check

Owner: Gayashan · Phase 6 · hours not counted · Priority M · Req: NFR-2 · Depends on: TT-025, TT-034, TT-042, TT-043, TT-052, TT-053, TT-064

**Goal:** Every number in the app, report and slides traces to real evidence.

**Steps:**
1. List each feature as implemented and verified / with limitations / not implemented / blocked, with evidence links and owner.
2. Check each claim in the report and slides against EvaluationArtifacts.

**Done when:**
- docs/testing/RELEASE_MANIFEST.md complete and reviewed by one more member.

#### TT-098 (TA-66) — Final report (each member writes their own sections)

Owner: Gayashan · Phase 6 · hours not counted · Priority M · Req: Assignment · Depends on: TT-097

**Goal:** A complete report ready for submission.

**Steps:**
1. Report outline: problem, related work, system, data, five experiments, results, limitations, AI use, contributions.
2. Each member writes their experiment section and contribution statement (1-2 h each, tracked in their own model card task).
3. Gayashan compiles, edits and checks consistency; AI use disclosed from docs/AI_USE.md.

**Done when:**
- Report PDF in the repo release, reviewed by all five.

#### TT-099 (TA-67) — Screenshots, demo script, slides and v1.0.0 release

Owner: Gayashan · Phase 6 · hours not counted · Priority M · Req: Assignment · Depends on: TT-093, TT-094, TT-097

**Goal:** Finished, tagged product and presentation by 20 Jan.

**Steps:**
1. Real screenshots from the final build.
2. Demo script with a safe offline path (benchmark + replay).
3. Slide deck: each member presents their part.
4. Tag v1.0.0 and publish the GitHub release with the report.

**Done when:**
- v1.0.0 tagged; slides and demo script ready for rehearsal before 25 Jan.

## 8. Approval

| Member | Approved (date) |
|---|---|
| Gayashan | Approved — 21 Dec 2026 |
| Lasal | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Yasith | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Hesara | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
| Pasindu | Approved verbally, recorded by Gayashan — 21 Dec 2026 |
