# TrafficTwin AI — Stage 01 Approval Record

**Date:** 2026-12-09 · **Review:** [`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md) (fresh Claude Code session), verdict **APPROVE WITH CONDITIONS**
**Status:** Gayashan accepted the verdict and decided the resolutions below on 2026-12-09. **All five members have signed §6** (Hesara, Lasal, Pasindu and Yasith on 2026-12-10; Gayashan on 2026-12-11), so **Stage 01 is approved with conditions**. C5 and C6 closed on 2026-12-25 and decision D2 replaced C3. C7 in §3 stays open.
**Timeline:** revised on 2026-12-10 to the 25 January 2027 deadline (§1c). "Day N" deadlines in §1–§2 are historical; §1c gives the dates that replace them.

## 1. Decisions by Gayashan (2026-12-09)

1. **B1 accepted.** *(Tooling superseded by §1a.)* All members use Claude Code. Critical reviews are fresh-session Claude Code reviews, followed by human review by each responsible member. Claude Code access for Lasal, Yasith, Hesara and Pasindu to be confirmed.
2. **B2 accepted.** Calibration and hold-out schedule revised; no calibration claim until enough data is verified as collected.
3. **U1 accepted.** Idea text makes calibration conditional on data (146 words).
4. **H1 accepted.** Entry waiting time is included in delay and journey-time metrics, with explicit definitions.
5. **H2 accepted.** The 240-run v1 benchmark is preserved as the reproducible fallback; a richer multi-input v2 is planned with baseline comparisons and leakage-safe evaluation.
6. **H3 and H4 accepted.** Feed schema verification, atomic downloads, duplicate prevention, gap detection, recovery and backup collection are prioritised; raw data is kept without unverified column meanings.
7. **H5 accepted with conditions.** Stages 02–04 run as one coordinated planning package with separate deliverables and gates; workload balanced across all five members; Day-7 feasibility gates for advanced modules without reducing the target scope.
8. **H6 accepted.** Rubric, AI-assistance policy and public-repository permission recorded as academic verification tasks.
9. **Medium and low findings** evaluated individually (§2).

## 1a. AI-tool correction by Gayashan (2026-12-09, supersedes the tooling part of decision 1)

Decision 1 assumed Claude Code access for all members. Gayashan has since confirmed that Lasal, Yasith, Hesara and Pasindu have access to Codex only. The team follows a **human-led, hybrid AI-assisted ADLC**:

- **Gayashan: Claude Code**, mainly for product discovery, requirements, system architecture, implementation planning, Gayashan's development tasks and system integration.
- **Lasal, Yasith, Hesara and Pasindu: Codex**, for their development, testing, debugging and peer reviews.
- **Agent instructions (Stage 05):** `AGENTS.md` is the authoritative shared file (engineering conventions, testing requirements, architecture constraints, agent behaviour rules); `CLAUDE.md` holds only Claude Code-specific instructions and references `AGENTS.md`. No duplicated or conflicting rules.
- **Reviews:** the Stage 01 fresh-session Claude Code review ([`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md)) remains valid review evidence with its independence caveat and is not repeated. Future reviews may use Claude Code, Codex or both, followed by human verification and approval by the responsible members.
- **Unchanged:** scope, member responsibilities, technical decisions, feasibility evidence, deadlines and fallbacks. B1's core finding (the review gate must not depend on a tool members lack) stays resolved, because each member now uses a tool they have.
- The §2 trace below is the historical record of the review resolution; rows affected by this correction are marked "see §1a".

## 1b. Lecturer's answers (reported by Gayashan, 2026-12-10)

- **AI tools:** any AI coding tools and agents may be used to develop the whole project (Q2).
- **Repository:** it may stay public (Q7).
- **Marking:** one mark for the whole group, not individual marks (part of Q1). The goal that every member gains practical ML experience (§5) is the team's own and is unchanged.
- **Still open:** the rubric and weighting, which the assignment brief says will be shared in upcoming lectures. No disclosure format was specified, so the team keeps `docs/AI_USE.md`.

## 1c. Timeline correction by Gayashan (2026-12-10)

The 14-day sprint (10–23 December) was set on the mistaken belief that the project was due on 25 December. The deadline is **Mon 25 January 2027** (tentative in the assignment brief). The plan now spreads the same work over the available weeks (`PROJECT_CONTEXT.md` §12):

| Earlier deadline | Now |
|---|---|
| Day 1 (10 Dec) | Sun 13 Dec; collectors as soon as possible |
| Days 2–3 (11–12 Dec): feasibility results, planning package sign-off | Sun 20 Dec |
| Day 4 (13 Dec): backend and frontend skeletons | Sun 27 Dec |
| Day 7 (16 Dec): feasibility gates | Sun 3 Jan |
| Day 10 (19 Dec): calibration run; modules integrated | 9–14 Jan; Wed 13 Jan |
| Day 11 (20 Dec): feature freeze | Sun 17 Jan |
| Day 14 (23 Dec): sprint release | Release candidate Thu 21 Jan |
| 15 Jan hard stop | Removed; 22–24 Jan is for rehearsal and fixes only |

- **Calibration data:** fit on 11 and 14–18 Dec PT, hold out 5–8 Jan PT, with a contingency fixed in advance (`FEASIBILITY` §5). This also replaces 10 Dec, which was lost to collector gaps. Lasal and Yasith approve it together with the completeness threshold.
- **Unchanged:** scope, owners, research questions, AI tools, gate evidence and fallbacks.
- **Sign-offs:** Hesara, Pasindu and Yasith signed before this change. Their entries stand as written. Gayashan confirmed the new timeline on 2026-12-11 and reported that the other four members have agreed to it (last column of §6).

## 1d. Code licence (reported by Gayashan, 2026-12-24)

- **Decision:** the source code is licensed under Apache-2.0 (D4, closes Q9).
- **Agreement:** all five members (Gayashan, Lasal, Yasith, Hesara and Pasindu) agreed, as reported by Gayashan on 2026-12-24.
- **Record:** `LICENSE` and `docs/decisions/ADR-004-apache-2.0-licence.md`.

## 2. Finding trace

Decision codes: **A** accepted · **AC** accepted with conditions · **P** partly accepted · **D** deferred (with reason).

| ID | Finding | Dec. | Correction made (2026-12-09) | Remaining action | Owner | Deadline |
|---|---|---|---|---|---|---|
| B1 | Gate and workflow required Codex; access for Lasal, Yasith, Hesara and Pasindu unconfirmed | A | Codex removed: `PROJECT_CONTEXT` §2, §10, §11, §13, §16; `PRODUCT_DISCOVERY` D8, §8. Single `CLAUDE.md` planned. [`docs/AI_USE.md`](../AI_USE.md) started | **See §1a:** Lasal, Yasith, Hesara and Pasindu use Codex; each confirms at sign-off | Lasal, Yasith, Hesara and Pasindu | Sign-off |
| B2 | Calibration timeline impossible as written | A | Fit 10–16 Dec PT weekdays (partial 9 Dec for pipeline testing only), hold out 17–18 Dec plus ≥1 detector; data complete 19 Dec 13:30 Colombo; optional 5–8 Jan hold-out; completeness threshold proposed (`FEASIBILITY` §5, `PROJECT_CONTEXT` §7.5, §12) | Approve the threshold; claim calibration only once mapping and threshold are met | Lasal + Yasith | Threshold Day 3; run Day 10 |
| U1 | Idea text over-committed on calibration | A | "a calibration workflow fits the simulation to matching sensor observations where data permits" (146 words; `PRODUCT_DISCOVERY` §1.1, `PROJECT_CONTEXT` §1.2) | Paste into the sheet manually | Gayashan | 10 Dec deadline |
| H1 | Entry (insertion) delay missing from targets | A | `entry_wait_s`, `total_delay_s`, `total_journey_time_s`, completion = arrived/loaded, write unfinished trips (`FEASIBILITY` §3, `PROJECT_CONTEXT` §7.1) | Closed 27 Dec 2026. §9.1 defines arrival accounting, entry wait and total delay (PR #14). | Lasal (runner), Yasith (protocol) | Day 3 |
| H2 | RQ1 thin; goals trivially met | A | v1 kept as fallback; v2 (4–6 factors, Latin hypercube, region hold-out) planned; goals relative to baselines and seed noise (`PROJECT_CONTEXT` §7.1, `PRODUCT_DISCOVERY` §4) | Closed 27 Dec 2026. §9.1 specifies grouped splits, the v2 design and seed-noise comparisons (PR #14). The v2 gate still applies. | Yasith + Lasal | Design Day 3; gate Day 7 |
| H3 | Feed mapping and data quality unresolved | A | Raw archive without column meanings; review's column profile kept only as a hypothesis (`FEASIBILITY` §4) | Verify mapping from an official source; Pacific-time header parsing; station-quality filters; corridor criteria | Hesara; criteria Lasal + Yasith | Day 2 |
| H4 | Collector single point of failure | A | `collect.py` v0.2: structural validation, atomic writes, no duplicates, rejected files kept raw and retried, SHA-256 manifest, completeness report, collector IDs. Tested (`FEASIBILITY` §4). **Bridge collector running since 2026-12-09 10:44 UTC** | Move to a VM; start a backup instance on a second machine; daily report | Hesara | Day 1 |
| H5 | Workload and stage compression | AC | Stages 02–04 as one package with separate deliverables and gates, signed off end of Day 3 (`PROJECT_CONTEXT` §11, §12); Day-7 gates (§4); rebalancing proposal (§5) | Members confirm the rebalancing. **UI page cap: deferred** to the planning package, to be decided from page workflows; `PROJECT_CONTEXT` §8 already allows combined views, and no target feature is cut | All | Day 3 |
| H6 | Academic policy open; repo already public | A | Recorded as verification tasks (`PRODUCT_DISCOVERY` Q1, Q2, Q7) | **Answered 2026-12-10, see §1b:** AI tools and a public repo are allowed. Remaining: record the rubric once it is shared | Gayashan | When shared in lectures |
| M1 | Corridor untested in SUMO; circular calibration risk | A | Fit vs evaluate rule and fallback area added (`FEASIBILITY` §5, F-03; `PRODUCT_DISCOVERY` D1) | F-03 statement and corridor choice | Lasal + Yasith | Day 2 |
| M2 | Forecasting and simulation not actually chained | A | "Geography only" stated; standard PEMS-BAY 70/10/20 split added (`PROJECT_CONTEXT` §7.2, `PRODUCT_DISCOVERY` §2, §4) | Flow forecasting from LargeST remains a stretch | Yasith | — |
| M3 | CV class mismatch (no three-wheeler class) | A | Total per direction as the primary metric; coarse class mapping; `rfdetr` without `[plus]` (`PROJECT_CONTEXT` §7.3, D3, D4) | Pipeline on an openly licensed clip **only if** one with clear terms is found; otherwise wait for the team clip | Gayashan | Day 2 |
| M4 | macOS setup path | A | Wheel limits recorded; team hardware recorded as 4 Windows (incl. Gayashan) and 1 macOS; supported path must be named (`FEASIBILITY` §1, success criteria) | Record the Mac's chip and OS; pick pip, Homebrew or Docker | macOS member | Day 1 |
| M5 | Success-criteria wording | A | GEH on hourly flows; reproducibility scoped to OS/SUMO/machine class; completion per H1; baseline-relative goals (`PRODUCT_DISCOVERY` §6) | — | — | Done |
| M6 | Public repo licensing | P | Data licence duties recorded (`FEASIBILITY` §2) | **LICENSE deferred** to Day 3: all five members must agree. **Data `NOTICE` deferred** until the first derived data file is committed (no data is committed yet). **Protect `main`** (require a PR and one reviewer) | All (licence); Gayashan (protection) | Licence Day 3; protection Day 1 |
| L1 | Existing-solutions table uncited | A | No-novelty note added (`PRODUCT_DISCOVERY` §3) | Literature pass: each member covers their own method (`FEASIBILITY` §7 note; see §5) | All | Day 2 |
| L2 | Hard stop and extension scope missing | A | Header and §12 of `PROJECT_CONTEXT`: extension = calibration evaluation, report, presentation, fixes; no new modules | — | — | Done |
| L3 | `.gitignore` gaps; empty README | P | `.gitignore` now excludes `*.gz`, `*.part`, archive folders | **README deferred** to Stage 05, when actual setup steps exist | Hesara | Stage 05 |
| L4 | `PROJECT_CONTEXT.md` too long for agents | D | Deferred to Stage 05: short `CLAUDE.md` linking to the context | **See §1a:** write `AGENTS.md` (shared) and `CLAUDE.md` (Claude Code-specific) | Gayashan, with Lasal, Yasith, Hesara and Pasindu reviewing `AGENTS.md` | Stage 05 |
| E7 | `main` unprotected; no licence | — | Covered by M6 | — | — | — |

## 3. Approval conditions for closing Stage 01

| # | Condition | Status (updated 2026-12-25) |
|---|---|---|
| C1 | B1 and B2 corrected in the documents | Done; all five members have signed (§6) |
| C2 | U1 text entered in the idea sheet before the deadline | Done (reported by Gayashan, 2026-12-10) |
| C3 | Collector running with integrity checks; VM primary and backup started | **Replaced by decision D2 on 2026-12-24** (TT-004, `FEASIBILITY` §4): the collector stays stopped and LargeST is used. History: bridge stopped 9 Dec 13:57 UTC (low laptop memory) and again 10 Dec 09:54 UTC (session closed); restarted 10 Dec 14:18 UTC, stopped after 14:58 UTC (low memory), ran again about 15:31–15:58 UTC, and was not running at 18:45 UTC. 10 Dec PT is lost as a fit day (`FEASIBILITY` §4). The VM and backup were never started |
| C4 | Lecturer questions asked (H6) | Done: answers reported by Gayashan on 2026-12-10 (§1b); rubric to follow in lectures |
| C5 | AI-tool access and machine survey reported by all members | **Closed 2026-12-25.** Tools: Claude Code for Gayashan; Codex for Lasal, Yasith, Hesara and Pasindu, with access confirmed by all four (Yasith and Pasindu on a Plus plan, reported by Gayashan). Machines: reported for all five members ([compute table](FEASIBILITY_AND_DATA.md#1-compute)). Hours: Gayashan, Hesara and Yasith, 1–2 per day, up to 2–3 when necessary; Lasal and Pasindu, free the full day on any day (reported by Gayashan; no number of hours given). Lasal consents to the use of his first name in the public GitHub repository. |
| C6 | Each member reviews the documents in their area and signs §6 | **Closed 2026-12-25.** 5 of 5 signed. Pasindu's review date is 2026-12-10, reported by Gayashan |
| C7 | H-level items closed before the planning-package sign-off (20 Dec) | H3 closed 26 Dec 2026 under D2. See [LargeST column definitions and sources](../../data/manifests/largest.md#column-interpretation) and [station quality checks](../../ingestion/sensors/README.md). The unused live-feed mapping remains unverified. H1 and H2 closed 27 Dec 2026 under [RQ1 §9.1](../research/ML_PROTOCOL.md#91-rq1--six-node-simulation-surrogate-tt-017-ta-24) in [PR #14](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/14). H5 rebalancing remains open. |

## 4. Feasibility gates (Sun 3 January 2027)

A failed gate changes that module's **depth** through its fallback; it does not remove the module from the target.

| Module | Evidence required by 3 January | If not met |
|---|---|---|
| Benchmark v1 (P0) | Revised network; 240 runs with entry-wait metrics and run status | Fewer seeds (documented); escalate as a P0 blocker |
| Benchmark v2 | v2 design fixed; v2 pilot runs valid; generation script works | RQ1 reported on v1 only |
| Surrogate (P0) | Baselines and RF trained and scored on validation | Re-plan within P0; no cut |
| OSM closures (P0) | Corridor network with ≥5 eligible closures; normal and closure runs through the runner | Fallback arterial area; SUMO-only estimates |
| Forecasting | Validation MAE/RMSE for ≥5 sensors at 3 horizons vs persistence | Single sensor |
| Calibration | Verified feed mapping; ≥4 fit days pass the threshold; pipeline tested on synthetic data | LargeST (if obtained and mapped), else labelled synthetic demo plus unmet real-data gate |
| CCTV | Counts and FPS on a permitted clip; manual counts for ≥1 interval | Total count, one direction; module reported blocked only if no permitted clip exists |
| CCTV adaptation (RQ3) | Annotated frames split by clip or time block; fine-tuning pilot runs on Gayashan's GPU | Threshold tuning only, plus Gayashan's surrogate experiment with Lasal |
| Flow forecasting (RQ5) | Verified mapping; ≥4 fit days pass the threshold; persistence baseline scored | LargeST; else Hesara's agreed PEMS-BAY variant |
| GPS (RQ6) | Porto subset cleaned with fixture tests; baselines and one model scored on validation | Smaller subset; else Pasindu's agreed fallback experiment |
| Full stack | One vertical slice: UI → API → SUMO job, plus one forecast view on real data | Re-plan integration; Streamlit only if the web frontend is a critical blocker (`PROJECT_CONTEXT` §9) |

## 5. Proposed workload distribution (revised 2026-12-09; pending team approval)

> **Note (2026-12-24):** task owners changed after this record was signed. Current owners are in `docs/planning/IMPLEMENTATION_PLAN.md`. The text below is kept as signed.

This replaces the earlier §5 proposal of the same day. TrafficTwin AI is an Applied Machine Learning assignment, so **every member owns one trained and evaluated ML experiment end to end**, plus the API, UI components and tests of their own module, built on shared foundations. Pretrained inference, data ingestion or UI work alone does not count as a member's ML experiment. Members approve or amend this in the planning package (20 Dec).

**Evaluation of the proposed allocation**
- **Kept as proposed:** Lasal surrogate regression (RQ1), Yasith speed forecasting (RQ2), Pasindu GPS travel-time regression on Porto (RQ6, an established task: trips are sampled every 15 s, so duration is known), Gayashan detector adaptation with a fallback.
- **Changed:** Hesara's forecasting experiment targets **flow** on the archived Dec 2026 feed (RQ5). PEMS-BAY has speed only, so this does not duplicate Yasith's work, and it reuses Yasith's feature and evaluation code. Its history is short (six December fit weekdays, complete 19 Dec), which limits seasonal baselines; LargeST flow is the longer-history alternative.
- **Not recommended as ML:** sensor anomaly detection. There are no ground-truth anomaly labels, so a detector could not be evaluated honestly. Data-quality rules stay in ingestion. Revisit only if a verified quality column provides labels.
- **GPS moves to Pasindu end to end** (data preparation, preprocessing, features, model), replacing the earlier Hesara/Pasindu split, so Pasindu does their own dataset understanding.
- **Calibration:** Lasal owns the protocol and runner; Hesara runs the parameter search and evaluation on Lasal's runner.
- **Integration:** Hesara builds the backend foundation and Pasindu the frontend foundation; each member integrates their own module through the agreed contracts. Gayashan coordinates architecture and integration reviews but is not the merge gate.

| Member (tool) | ML experiment | Fallback experiment | Module engineering | Shared work |
|---|---|---|---|---|
| Gayashan (Claude Code) | RQ3: CCTV counting; tune confidence and line-zone thresholds on a validation segment; fine-tune an Apache-2.0 RF-DETR size on team-annotated frames, including a three-wheeler class; compare with the pretrained model on a held-out segment | If fine-tuning is impractical by 3 January: a separately evaluated surrogate for the OSM corridor with Lasal, plus threshold tuning | CV pipeline; CV API, page and tests | Planning package coordination, architecture, integration reviews |
| Lasal (Codex) | RQ1: surrogate regression on v1 and v2 (baselines, LR, RF, optional XGBoost; tuning; error analysis) | v1 only | SUMO runner, v1 and v2 generation, OSM closures, calibration protocol; scenario API, page and tests | Metric definitions with Yasith |
| Yasith (Codex) | RQ2: 15/30/60-min speed forecasting on PEMS-BAY, two splits | Single sensor | Forecasting API, view and tests | ML protocol template and shared evaluation module for all experiments |
| Hesara (Codex) | RQ5 (feasibility-dependent): 15/30/60-min flow forecasting on the archived feed | LargeST flow; else a forecasting variant on PEMS-BAY agreed with Yasith | Collector, ingestion and data quality; calibration parameter search and evaluation; sensor API, page and tests | Backend foundation: API skeleton, jobs, persistence, CI, deployment |
| Pasindu (Codex) | RQ6 (feasibility-dependent): taxi trip travel-time regression from features known at trip start | Smaller subset; else a surrogate-target experiment agreed with Lasal | Porto preparation, trajectory cleaning, geospatial features; GPS API, view and tests | Frontend foundation: app shell, map and chart components, end-to-end test harness; second manual counter for CCTV |

**Individual ML learning outcomes.** Each member personally does all nine steps for their own experiment; rows 7–9 are the same for everyone.

| Step | Gayashan | Lasal | Yasith | Hesara | Pasindu |
|---|---|---|---|---|---|
| 1 Problem and data | Clips, class taxonomy incl. three-wheelers | Run schema, factor space | PEMS-BAY sensors, missingness | Feed schema, mapping, completeness | Porto schema, 15-s sampling, missing-data flag |
| 2 EDA | Class and direction mix, occlusion | Outcomes vs factors, seed noise | Daily and weekly patterns, sensor correlation | Flow profiles, gaps per station | Trip length and duration, outliers |
| 3 Preprocessing and features | Frame sampling, annotation, clip or time-block split | Factor encoding, v2 Latin hypercube design | Lags, rolling means, calendar | Interval alignment, flow lags (shared code) | Trajectory cleaning, distance, origin cell, time features |
| 4 Baseline | Pretrained detector, default thresholds | Dummy, per-closure constant, interpolation | Persistence, seasonal | Persistence, historical mean | Mean by hour; distance ÷ median speed |
| 5 Training | Threshold tuning, fine-tuning | LR, RF, optional XGBoost | Direct RF/GBM per horizon | Direct RF/GBM per horizon | LR, RF or GBM |
| 6 Evaluation and error analysis | Count error by direction and class, FPS | MAE/RMSE/R² by target and closure vs seed noise | By horizon, sensor, peak | By horizon, station, missing data | By trip length and time of day |
| 7 Integration and testing | Own API endpoint, UI component, unit and contract tests | ← | ← | ← | ← |
| 8 Documentation | Model card, protocol section, `AI_USE.md` entries, contribution statement | ← | ← | ← | ← |
| 9 Viva | Explains own method; learning sessions 20 Dec, 3 Jan, 10 Jan | ← | ← | ← | ← |

**Estimated effort (hours; rough planning estimates, not measurements).** Gayashan, Hesara and Yasith each report 1–2 hours a day, up to 2–3 when necessary. Lasal reports about 6 hours a day from 10–23 December. Pasindu had not reported hours. (Update 2026-12-25: Lasal and Pasindu are free the full day on any day, reported by Gayashan.) At 1–2 hours every day, capacity is about 39–78 h to the 17 January freeze (39 days) and 46–92 h to 24 January (46 days). The estimates below need about 1.3–1.7 hours **every** day to 24 January, so steady work matters and days off must be made up.

| Member | ML experiment | Module engineering | Shared work | Docs, reviews, sessions, viva | Total |
|---|---|---|---|---|---|
| Gayashan | 24–32 | 16–20 | 14–18 | 8–10 | 62–80 |
| Lasal | 18–24 | 33–44 | — | 8–10 | 59–78 |
| Yasith | 34–42 | 8–10 | 12–16 | 8–10 | 62–78 |
| Hesara | 14–20 | 30–38 | 10–14 | 6–8 | 60–80 |
| Pasindu | 26–34 | 9–11 | 16–20 | 8–10 | 59–75 |

**Dependencies and resources**

| Member | Needs | By |
|---|---|---|
| All | Contracts and ML protocol template (Yasith) | 20 Dec |
| All | Backend skeleton (Hesara) and frontend shell (Pasindu) | 27 Dec |
| Gayashan | Filming check (Q3) and a team clip; open-source annotation tool (licence to check); Gayashan's RTX 4050 6 GB for fine-tuning | 27 Dec |
| Lasal | SUMO on Lasal’s Apple silicon Mac (verify the native macOS installation and pilot); corridor choice with Yasith; Hesara for the calibration search | 20 Dec; 4 Jan |
| Yasith | PEMS-BAY (downloaded and verified); CPU is sufficient | 13 Dec |
| Hesara | VM and verified feed mapping; fit days complete 19 Dec, hold-out days 9 Jan; Yasith's feature and evaluation code; Lasal's runner | VM 11 Dec; mapping 20 Dec; code 27 Dec |
| Pasindu | Porto zip (509 MB, CC BY 4.0) on their machine; CPU is sufficient | 20 Dec |

**Peer review and shared learning.** ML reviews: Gayashan reviews Lasal, Lasal reviews Pasindu, Pasindu reviews Gayashan, and Yasith and Hesara review each other. Each review uses the reviewer's AI tool (§1a) and ends with human verification. Three 45-minute learning sessions (20 Dec, 3 Jan and 10 Jan) cover each member's data, baseline and error analysis.

**Remaining risks**
- At the lower reported availability (1 hour a day) no estimate fits. If a member cannot average about 1.5 hours a day, fallbacks apply in the order of `PROJECT_CONTEXT.md` §12.2.
- Gayashan carries CV plus coordination, and fine-tuning depends on filming permission and annotation time.
- RQ5 rests on about six weekdays of training history and on the column mapping; results must be framed as short-history evidence.
- Six ML experiments need consistent protocols: Yasith's template and evaluation module, and peer review, guard this.
- The idea text needs no change: it promises GPS travel-speed analytics, not prediction, so RQ5 and RQ6 are not over-claimed.

## 6. Team approval checklist and sign-off

Each member checks the items below, at least those in their area, then records a decision in the sign-off table. A checked box means "I have reviewed this"; it does not mark a pending action as done (open actions are tracked in §3).

**Scope**
- [ ] The full expanded scope is kept: six-node benchmark v1 (v2 planned), ML surrogate, OSM closures, 15/30/60-min forecasting, calibration where data permits, CCTV counting, GPS analytics, sensors and the full-stack app (`PRODUCT_DISCOVERY` §5–6).
- [ ] The 3 January gates change a module's depth, never remove it (§4).
- [ ] Final idea text, 146 words (`PRODUCT_DISCOVERY` §1.1).

**Responsibilities**
- [x] Proposed workload distribution (§5): my ML experiment and fallback, my module's API, UI and tests, my share of the shared foundations, and whether the effort estimate fits my available hours.
- [ ] Learning outcomes (§5): I will personally do all nine steps for my experiment and explain it at the viva.
- [ ] ML peer reviews (Gayashan→Lasal, Lasal→Pasindu, Pasindu→Gayashan, Yasith↔Hesara) and learning sessions on 20 Dec, 3 Jan and 10 Jan.
- [ ] Owners of the first feasibility packages F-01 to F-08 (`FEASIBILITY` §7).

**AI tools and disclosure**
- [x] My tool is correct: Claude Code for Gayashan, Codex for Lasal, Yasith, Hesara and Pasindu (§1a), and I have access to it.
- [ ] Reviews may use Claude Code, Codex or both, then human verification by the responsible members; the Stage 01 review is not repeated.
- [ ] Stage 05 prepares `AGENTS.md` (shared rules) and `CLAUDE.md` (Claude Code-specific, references `AGENTS.md`).
- [ ] AI-assisted work is logged in `docs/AI_USE.md`, naming the tool; no AI co-authors in Git commits.

**Hardware**
- [ ] Team: five members, four on Windows (Hesara has two machines) and one on macOS. Each member reports RAM, GPU, free disk and Docker (F-07); the macOS member also reports the chip, macOS version and SUMO install path.

**Deadlines**

| When | Action | Owner |
|---|---|---|
| Before Fri 11 Dec, 13:30 Colombo | Collector running independently of Gayashan's laptop (11 Dec PT is the first fit day), then a backup instance | Hesara |
| Done 11 Dec | All five sign-offs recorded | All |
| Done 25 Dec (was due 13 Dec) | Pasindu: OS, CPU, RAM, available hours, Codex access. Lasal: January availability. Yasith: Codex access | Pasindu, Lasal, Yasith |
| Sun 13 Dec | Protect `main` | Gayashan |
| Sun 20 Dec | Verified feed column mapping; Porto subset and fixtures; corridor choice and completeness threshold; ML protocol template | Hesara; Pasindu; Lasal + Yasith; Yasith |
| Sun 20 Dec | Literature pass; code licence; planning package signed off, including §5; H-level items closed (C7) | All |
| Sun 27 Dec | Backend skeleton; frontend shell; shared evaluation module | Hesara; Pasindu; Yasith |
| Sun 3 Jan | Feasibility gates (§4) | Module owners |
| 9–14 Jan | Calibration on the January hold-out | Lasal + Hesara |
| Wed 13 Jan | All modules integrated at minimum depth | All |
| Sun 17 Jan | Feature freeze | All |
| Thu 21 Jan | Release candidate; report complete | All |
| 22–24 Jan | Rehearsal and fixes only | All |
| **Mon 25 Jan 2027** | **Project deadline: presentation and submission (tentative)** | All |

**Remaining actions:** C7 in §3, plus: Gayashan records the rubric once it is shared.

**Sign-off.** Each member reviews `PRODUCT_DISCOVERY.md`, `FEASIBILITY_AND_DATA.md` and this record, at least the parts in their area, and records a decision here.

| Member | Reviewed on | Decision (approve / approve with comments / object) | Comments | Confirms new timeline, §1c (date) |
|---|---|---|---|---|
| Gayashan | 2026-12-11 | Approve | Available 1–2 hours per day, extending to 2–3 hours when necessary | 2026-12-11 |
| Lasal | 2026-12-10 | Approve with comments | I agree with the proposed RQ1 workload and the v1-only fallback if v2 is not ready. Codex access is confirmed. I can give about 6 hours/day from 10–23 Dec. I still need to verify the native SUMO installation and pilot on my Mac and confirm my January availability. | Agreed (reported by Gayashan, 2026-12-11) |
| Yasith | 2026-12-10 | Approved with comments | Available 1–2 hours per day, extending to 2–3 hours when necessary | Agreed (reported by Gayashan, 2026-12-11) |
| Hesara | 2026-12-10 | Approve with comments | Codex access confirmed. Comfortable with the proposed responsibilities and workload. Available 1–2 hours per day, extending to 2–3 hours when necessary. With AI assistance and shared components, I believe the workload is manageable. Comfortable with my first name appearing in the public GitHub repository. | Agreed (reported by Gayashan, 2026-12-11) |
| Pasindu | 2026-12-10 | Approve | Free the full day on any day. Codex access confirmed. (Date and comments reported by Gayashan, 2026-12-25) | Agreed (reported by Gayashan, 2026-12-11) |

Note: Gayashan's row was entered on their instruction. Pasindu's decision was committed from Pasindu's account on 2026-12-10 (`7874f7c`), which matches the review date added on 2026-12-25. Also reported by Gayashan on 2026-12-25: Yasith's Codex access, and that Lasal is free the full day in January.
