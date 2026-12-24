# TrafficTwin AI — Product Discovery (Stage 01)

**Version:** 1.2 (timeline revised to 25 January 2027) · **Date:** 2026-12-11 · **Status:** Approved with conditions; signed by all five members (2026-12-11)
**Prepared by:** Claude Code with Gayashan · **Reviewed by:** a fresh Claude Code session ([`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md)); resolution in [`APPROVAL_RECORD.md`](APPROVAL_RECORD.md)
**Companion:** [`FEASIBILITY_AND_DATA.md`](FEASIBILITY_AND_DATA.md) (evidence, spikes, data plan, risks, first feasibility tasks)
**Authority:** `PROJECT_CONTEXT.md` v1.3. This file records discovery decisions and evidence; it does not replace the PRD, architecture or ML protocol.

---

## 1. Academic status (updated 2026-12-10)

| Item | Status | Evidence |
|---|---|---|
| Idea submission | **Submitted as Group 11.** Gayashan has updated the sheet with the final text (§1.1). | Reported by Gayashan, 2026-12-10 |
| Originally submitted scope (131 words) | Simulation-first: SUMO data, regression surrogates, closures, web app. Lists "real-world traffic data integration, live monitoring, advanced forecasting" as **future** work. | Idea sheet read through the Drive connector on 2026-12-09, before the update |
| Scope change | The expanded scope **extends** the submitted idea. The description is updated (§1.1); lecturer approval is not required. | Gayashan's decision, 2026-12-09 |
| Sheet edit | Gayashan updates the sheet **manually**. No agent writes to it. | Gayashan's instruction |
| AI tooling | **Hybrid:** Gayashan uses Claude Code; Lasal, Yasith, Hesara and Pasindu use Codex. Reviews by Claude Code, Codex or both, followed by human verification by the responsible members | Gayashan's decision, 2026-12-09 (`APPROVAL_RECORD.md` §1a, superseding the B1 decision) |
| Academic verification | AI coding tools and agents are allowed for the whole project, the repository may stay public, and the group receives one shared mark. The rubric is **open**. | Lecturer's answers, reported by Gayashan 2026-12-10 (`APPROVAL_RECORD.md` §1b) |
| Timeline | Project deadline **Mon 2027-01-25** (tentative in the brief). Part-time work from 2026-12-10; gates 3 Jan, feature freeze 17 Jan, release candidate 21 Jan. Replaces the 14-day sprint. | Gayashan, 2026-12-10 (`APPROVAL_RECORD.md` §1c) |

### 1.1 Final idea text (for manual entry)

**Title:** TrafficTwin AI: An AI-Powered Traffic Simulation, Short-Term Forecasting and What-If Scenario Analysis Platform

**Description (146 words):**

> TrafficTwin AI is a traffic decision-support platform combining machine learning, computer vision and SUMO traffic simulation to help planners evaluate road interventions before real-world implementation. Supervised regression models trained on reproducible SUMO experiments act as fast surrogates, estimating speed, delay, journey time and completion rate under varying demand and road closures. Users select roads to close on a real OpenStreetMap network and compare simulated outcomes. Separate time-series models forecast traffic 15, 30 and 60 minutes ahead using recorded freeway sensor data, and a calibration workflow fits the simulation to matching sensor observations where data permits. A pretrained detector and tracker count vehicles in recorded road video, while recorded GPS trajectories provide travel-speed analytics. An interactive web application visualises road networks, observations, forecasts and scenario comparisons. Models are evaluated against simple baselines using MAE, RMSE, R², vehicle-counting error and runtime, clearly distinguishing measured, simulated and predicted results.

Calibration is promised only "where data permits" (U1). The title drops "Digital Twin", which `PROJECT_CONTEXT.md` §1 allows only once a synchronized feed and validated calibration are demonstrated.

## 2. Problem and users

**Problem hypothesis (not a verified market gap):** Planners and researchers want to compare interventions, such as closing a road, without disrupting real traffic. Detailed simulation takes setup time and expertise, and observed traffic data is fragmented across video, GPS and detector sources. TrafficTwin tests whether one provenance-aware workflow, combining observation, forecasting, simulation and an ML surrogate, adds practical value.

**Representative users:** traffic engineers, urban-planning analysts, road-works planners, researchers and students. **Immediate audiences:** the university panel and portfolio reviewers.

**Primary journey:** pick a workspace → inspect observations and their provenance → view 15/30/60-min forecasts → configure normal vs closure scenarios → compare simulated and ML-estimated outcomes → review uncertainty, evaluation and limits. Forecasting and simulation share the corridor's **geography only**: PEMS-BAY is speed-only, so forecasts do not drive SUMO demand.

## 3. Existing solutions and differentiation

*From general domain knowledge. Every claim must be cited from primary sources in the final report (literature pass by 20 Dec, split by module owner). Surrogate modelling of traffic simulation and graph-based speed forecasting are established research areas: make no novelty claim.*

| Category | Examples | Gap TrafficTwin targets |
|---|---|---|
| Commercial microsimulation | PTV Vissim, Aimsun Next | Licensed, expert-operated; no bundled ML surrogate or observation pipeline for students |
| Open-source simulation | Eclipse SUMO (used here), MATSim | Powerful engines, but scenario comparison, surrogate and forecasting are not one guided workflow |
| Traffic forecasting research | DCRNN on METR-LA/PEMS-BAY ([repo](https://github.com/liyaguang/DCRNN)) and successor graph models | Research code, not an end-user product; no link to what-if simulation |
| Consumer traffic services | Navigation-app traffic layers | Observe and forecast only; no intervention analysis; proprietary |

**Differentiation (claimed only once built and measured):** one application that keeps observation, forecasting and what-if simulation separate yet connected, labels provenance on every value, and evaluates every ML component honestly against simple baselines.

## 4. ML research questions

| # | Question | Data | Baselines |
|---|---|---|---|
| RQ1 | Can regression surrogates estimate held-out SUMO outcomes (speed, total delay including entry wait, total journey time, completion) better than simple baselines, and faster than simulation? | **v1:** 240-run six-node benchmark (protected fallback). **v2 (planned):** 4–6 factors sampled by Latin hypercube, whole regions held out for test | Dummy mean; per-closure constant; piecewise-linear interpolation; seed-noise floor |
| RQ2 | Do horizon-specific tree models beat persistence for 15/30/60-min speed forecasts? | PEMS-BAY 2017, 5-min speed: corridor subset (70/15/15) **and** the standard 70/10/20 split for comparability | Last-value and seasonal persistence |
| RQ3 | How accurately does a detector plus tracker count line crossings, and does threshold tuning or fine-tuning on team-annotated frames (including three-wheelers) reduce count error versus the pretrained model? Primary metric: **total vehicles per direction** | Team-recorded clips with manual counts and annotated frames, split by clip or time block | Pretrained detector at default thresholds; manual count |
| RQ4 | Where data permits, does fitting a few demand/route parameters reduce simulated-vs-observed error on **held-out days and detectors**? | Archived PeMS feed (flow + speed); LargeST fallback | Uncalibrated simulation |
| RQ5 (feasibility-dependent) | Do horizon-specific models beat persistence for 15/30/60-min **flow** forecasts on the archived Dec 2026 feed? | Archived feed after mapping verification; LargeST flow alternative | Persistence; historical mean |
| RQ6 (feasibility-dependent) | Can regression models predict taxi trip travel time from features known at trip start better than simple baselines? | Porto taxi subset, chronological split | Mean by hour; distance ÷ median speed |

Proposed owners (`APPROVAL_RECORD.md` §5): RQ1 Lasal, RQ2 Yasith, RQ3 Gayashan, RQ4 Lasal with Hesara, RQ5 Hesara, RQ6 Pasindu. Each member owns one trained and evaluated experiment; RQ5 and RQ6 have named fallback experiments. RQ4 is optimisation and validation rather than supervised learning.

**Pilot evidence for RQ1** (feasibility doc §3, confirmed by the independent review):
- One six-node run takes 0.18–0.64 s, so a six-node "speedup" is not a selling point.
- Under closure at 1400 veh/h, mean **entry wait** is 42.2 s (max 106.6 s) and is missing from SUMO time loss (162.9 s). Delay and journey targets therefore include it (H1).
- A constant per closure state already gives about 2.6 km/h speed MAE in-sample. v1 alone is academically thin, so goals become baseline- and noise-relative and v2 is planned (H2).

## 5. Scope decisions (discovery)

| Decision | Choice | Rationale |
|---|---|---|
| D1 Real-data workspace | **Bay Area PeMS freeway corridor** (SR-87 or a US-101 segment, San José). Forecasting, calibration and OSM closures share one site. Fallback if no corridor passes by 20 Dec: a small arterial area in the same region | Only verified, lawful same-site sensor data obtainable in time |
| D2 Flow source | **Archive the public Caltrans 5-min feed**: bridge collector since 9 Dec, with gaps (`FEASIBILITY_AND_DATA.md` §4); free cloud VM as primary as soon as possible; a second independent instance as backup. **LargeST** (CC BY-NC 4.0) as fallback | PEMS-BAY is speed-only; the feed keeps about 35 minutes |
| D3 CCTV source | **Team-recorded clip** of a public road (Sri Lanka) after the filming check (Q3); manual counts; raw video not published. Until then, build the pipeline on an openly licensed clip if one with clear terms is found | Owned footage; no plates or faces shown |
| D4 Detector licence | **RF-DETR N/S/M (Apache-2.0)**, `rfdetr` pinned **without** `[plus]`; **supervision** (MIT); no AGPL dependencies | Public repo intended to be permissively licensed |
| D5 GPS | **UCI Porto taxi** (CC BY 4.0), bounded subset, separate workspace; no map matching in the minimum target. **Pasindu owns GPS end to end**: data preparation, preprocessing, features and the travel-time experiment (RQ6) (proposed, `APPROVAL_RECORD.md` §5) | Verified licence and schema |
| D6 Benchmarks | **v1** (240 runs) preserved as the reproducible fallback; **v2** multi-factor benchmark planned with leakage-safe region hold-out | Pilot evidence; review H2 |
| D7 Workspaces | Bay Area corridor · six-node benchmark · Porto GPS · Sri Lanka CCTV clip, never merged into one synchronized network | `PROJECT_CONTEXT.md` §3, §6.1 |
| D8 AI tooling | Human-led, hybrid AI-assisted ADLC: Claude Code (Gayashan) for discovery, requirements, architecture, planning, Gayashan's tasks and integration; Codex (Lasal, Yasith, Hesara and Pasindu) for their development, testing, debugging and peer reviews. Reviews by Claude Code, Codex or both, then human verification. Stage 05 adds `AGENTS.md` (shared rules) and `CLAUDE.md` (Claude Code-specific, references `AGENTS.md`). AI use logged in `docs/AI_USE.md`; no AI co-authors in Git | Review B1; corrected in `APPROVAL_RECORD.md` §1a |
| D9 Planning | Stages 02–04 as one coordinated package (14–20 Dec) with separate PRD, architecture/contracts and implementation-plan deliverables and gates; 3 January feasibility gates per advanced module | Review H5 |

**Non-goals:** unchanged from `PROJECT_CONTEXT.md` §4, plus: no Colombo calibration claim; no unconditional calibration claim; no "live monitoring" claim (archived feed data is shown as recorded replay); no LSTM/GNN until a strong baseline exists; no ML sensor anomaly detection without ground-truth labels.

## 6. Success criteria (measurable, evidence-based)

These define what must be **evidenced**, not which scores must be reached. Accuracy goals are relative to baselines and the seed-noise floor, never absolute numbers fixed in advance.

| Module | Done means (verifiable) | Fallback if blocked |
|---|---|---|
| Six-node benchmark v1 | Revised network frozen with rationale; 240/240 runs with status, seed, versions, raw outputs and unfinished trips written; re-running a seed reproduces its metrics **on the same OS, SUMO version and machine class** | Fewer seeds per scenario (documented); congested runs never dropped |
| Surrogate (RQ1) | Baselines, LR and RF (XGBoost optional) on untouched test data; MAE/RMSE/R² per target and per closure group, compared with baselines and seed noise; targets include entry wait; completion = arrived/loaded; measured latency vs SUMO on the same machine | v1 only if v2 misses its 3 January gate; report negative results |
| OSM closures | Bounded corridor network; at least 5 eligible closable edges; normal vs closure run; no-route case rejected clearly | SUMO-only estimates on OSM; ML stays on the benchmark |
| Forecasting (RQ2) | At least 5 corridor sensors; chronological 70/15/15 plus the standard 70/10/20 split; MAE/RMSE at +15/+30/+60 vs persistence on test; replay labelled "recorded 2017" | Single sensor |
| Flow forecasting (RQ5) | Verified mapping; ≥4 fit days pass the threshold; MAE/RMSE at +15/+30/+60 vs persistence on the January hold-out (feasibility §5), framed as short-history evidence | LargeST flow; else the agreed PEMS-BAY variant with Yasith |
| Sensors | PEMS-BAY imported with manifest; archived feed stored raw, with column meanings assigned only after verification | PEMS-BAY only |
| Calibration (RQ4) | Feed mapping verified; completeness threshold met (feasibility §5); fit on 11 and 14–18 Dec PT, hold out 5–8 Jan PT and ≥1 detector; GEH on **hourly** flows, count MAE/RMSE, speed MAE vs uncalibrated | LargeST 2017 flow; else a labelled synthetic parameter-recovery demo and an unmet real-data gate |
| CCTV (RQ3) | At least one own 2–5 min clip end to end; two members count independently; total-per-direction count error (primary), coarse per-class error with three-wheeler confusion; FPS on GPU and CPU; pretrained vs tuned or fine-tuned model on a held-out segment | One direction; total count only |
| GPS (RQ6) | Porto subset prepared and cleaned; segment speeds and travel times aggregated; fixture trajectories checked by hand; travel-time models vs baselines on a chronological test split | Smaller subset; else the agreed fallback experiment |
| Product | Primary journey works UI → API → engines on real data; Playwright smoke test passes; install documented on clean Windows and on the **named supported macOS path** (pip on Apple Silicon macOS 15+, else Docker); CI green | Combined pages; no hosting |

## 7. Open questions

| # | Question | Owner | Needed by |
|---|---|---|---|
| Q1 | Assessment rubric and weighting. Group marking (one mark for the whole group) **confirmed** 2026-12-10; the rest will be shared in upcoming lectures | Gayashan | When shared |
| Q2 | AI-assistance policy: **answered** 2026-12-10, any AI coding tools and agents are allowed. No disclosure format specified; the team keeps `docs/AI_USE.md` | Gayashan | Done |
| Q3 | University guidance on filming public roads for the CCTV clip | Gayashan | Before recording |
| Q4 | Free VM provider and owner for the primary collector; host for the backup collector | Hesara | Before 11 Dec 13:30 Colombo |
| Q5 | Final corridor: SR-87 vs US-101 segment, judged on station health, speed availability, ramp-detector coverage, detour and OSM quality | Lasal + Yasith | 20 Dec |
| Q6 | Machine details and available hours: **answered** 2026-12-25 (reported by Gayashan), see `FEASIBILITY_AND_DATA.md` §1 and `APPROVAL_RECORD.md` C5 | Pasindu, Lasal | Done |
| Q7 | Public repository before grading: **answered** 2026-12-10, allowed | Gayashan | Done |
| Q8 | AI-tool access: **answered** 2026-12-09 (Gayashan): Lasal, Yasith, Hesara and Pasindu have Codex. Confirmed by all four (Yasith and Pasindu on 2026-12-25, reported by Gayashan) | Yasith, Pasindu | Done |
| Q9 | Code licence: **answered** 2026-12-24, Apache-2.0, agreed by all five members (reported by Gayashan) | All | Done |

## 8. Stage 01 gate

Stage 01 closes when all of the following hold:
1. All five members have reviewed this document and the feasibility doc (the human review step of D8).
2. The conditions in [`APPROVAL_RECORD.md`](APPROVAL_RECORD.md) §3 are met or have an owner and deadline.
3. Each member's sign-off is recorded there.

A fresh-session critical review has been recorded ([`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md)), and Gayashan accepted its verdict on 2026-12-09. Feasibility tasks continue meanwhile.

**Gate result (2026-12-11):** met. All five members have signed, and the open conditions (C3, C5, C7) have owners and deadlines.
