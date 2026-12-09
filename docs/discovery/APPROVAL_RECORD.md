# TrafficTwin AI — Stage 01 Approval Record

**Date:** 2026-12-09 · **Review:** [`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md) (fresh Claude Code session), verdict **APPROVE WITH CONDITIONS**
**Status:** M01 accepted the verdict and decided the resolutions below on 2026-12-09. **M02–M05 have not yet reviewed them.** Stage 01 is not approved until §6 is signed.
Sprint dates used: Day 1 = Thu 10 Dec, Day 2 = 11 Dec, Day 3 = 12 Dec, Day 7 = Wed 16 Dec, Day 10 = Sat 19 Dec, Day 11 (freeze) = Sun 20 Dec, Day 14 = Wed 23 Dec 2026; hard stop 15 Jan 2027.

## 1. Decisions by M01 (2026-12-09)

1. **B1 accepted.** All members use Claude Code. Critical reviews are fresh-session Claude Code reviews, followed by human review by each responsible member. Claude Code access for M02–M05 to be confirmed.
2. **B2 accepted.** Calibration and hold-out schedule revised; no calibration claim until enough data is verified as collected.
3. **U1 accepted.** Idea text makes calibration conditional on data (146 words).
4. **H1 accepted.** Entry waiting time is included in delay and journey-time metrics, with explicit definitions.
5. **H2 accepted.** The 240-run v1 benchmark is preserved as the reproducible fallback; a richer multi-input v2 is planned with baseline comparisons and leakage-safe evaluation.
6. **H3 and H4 accepted.** Feed schema verification, atomic downloads, duplicate prevention, gap detection, recovery and backup collection are prioritised; raw data is kept without unverified column meanings.
7. **H5 accepted with conditions.** Stages 02–04 run as one coordinated planning package with separate deliverables and gates; workload balanced across M01–M05; Day-7 feasibility gates for advanced modules without reducing the target scope.
8. **H6 accepted.** Rubric, AI-assistance policy and public-repository permission recorded as academic verification tasks.
9. **Medium and low findings** evaluated individually (§2).

## 2. Finding trace

Decision codes: **A** accepted · **AC** accepted with conditions · **P** partly accepted · **D** deferred (with reason).

| ID | Finding | Dec. | Correction made (2026-12-09) | Remaining action | Owner | Deadline |
|---|---|---|---|---|---|---|
| B1 | Gate and workflow required Codex; M02–M05 access unconfirmed | A | Codex removed: `PROJECT_CONTEXT` §2, §10, §11, §13, §16; `PRODUCT_DISCOVERY` D8, §8. Single `CLAUDE.md` planned. [`docs/AI_USE.md`](../AI_USE.md) started | Each member confirms Claude Code access; a member without access records the tool used in `AI_USE.md` | M02–M05 | Day 1 |
| B2 | Calibration timeline impossible as written | A | Fit 10–16 Dec PT weekdays (partial 9 Dec for pipeline testing only), hold out 17–18 Dec plus ≥1 detector; data complete 19 Dec 13:30 Colombo; optional 5–8 Jan hold-out; completeness threshold proposed (`FEASIBILITY` §5, `PROJECT_CONTEXT` §7.5, §12) | Approve the threshold; claim calibration only once mapping and threshold are met | M02 + M03 | Threshold Day 3; run Day 10 |
| U1 | Idea text over-committed on calibration | A | "a calibration workflow fits the simulation to matching sensor observations where data permits" (146 words; `PRODUCT_DISCOVERY` §1.1, `PROJECT_CONTEXT` §1.2) | Paste into the sheet manually | M01 | 10 Dec deadline |
| H1 | Entry (insertion) delay missing from targets | A | `entry_wait_s`, `total_delay_s`, `total_journey_time_s`, completion = arrived/loaded, write unfinished trips (`FEASIBILITY` §3, `PROJECT_CONTEXT` §7.1) | Implement in the re-pilot; fix in `ML_PROTOCOL.md` | M02 (runner), M03 (protocol) | Day 3 |
| H2 | RQ1 thin; goals trivially met | A | v1 kept as fallback; v2 (4–6 factors, Latin hypercube, region hold-out) planned; goals relative to baselines and seed noise (`PROJECT_CONTEXT` §7.1, `PRODUCT_DISCOVERY` §4) | Fix the v2 design in the planning package; v2 subject to its Day-7 gate | M03 + M02 | Design Day 3; gate Day 7 |
| H3 | Feed mapping and data quality unresolved | A | Raw archive without column meanings; review's column profile kept only as a hypothesis (`FEASIBILITY` §4) | Verify mapping from an official source; Pacific-time header parsing; station-quality filters; corridor criteria | M04; criteria M02 + M03 | Day 2 |
| H4 | Collector single point of failure | A | `collect.py` v0.2: structural validation, atomic writes, no duplicates, rejected files kept raw and retried, SHA-256 manifest, completeness report, collector IDs. Tested (`FEASIBILITY` §4). **Bridge collector running since 2026-12-09 10:44 UTC** | Move to a VM; start a backup instance on a second machine; daily report | M04 | Day 1 |
| H5 | Workload and stage compression | AC | Stages 02–04 as one package with separate deliverables and gates, signed off end of Day 3 (`PROJECT_CONTEXT` §11, §12); Day-7 gates (§4); rebalancing proposal (§5) | Members confirm the rebalancing. **UI page cap: deferred** to the planning package, to be decided from page workflows; `PROJECT_CONTEXT` §8 already allows combined views, and no target feature is cut | All | Day 3 |
| H6 | Academic policy open; repo already public | A | Recorded as verification tasks (`PRODUCT_DISCOVERY` Q1, Q2, Q7) | One lecturer message: rubric, AI policy and disclosure format, public repo before grading. If public is not allowed, or no answer arrives before Stage 06, M01 decides whether to make the repo private | M01 | Send Day 1; answer before Stage 06 |
| M1 | Corridor untested in SUMO; circular calibration risk | A | Fit vs evaluate rule and fallback area added (`FEASIBILITY` §5, F-03; `PRODUCT_DISCOVERY` D1) | F-03 statement and corridor choice | M02 + M03 | Day 2 |
| M2 | Forecasting and simulation not actually chained | A | "Geography only" stated; standard PEMS-BAY 70/10/20 split added (`PROJECT_CONTEXT` §7.2, `PRODUCT_DISCOVERY` §2, §4) | Flow forecasting from LargeST remains a stretch | M03 | — |
| M3 | CV class mismatch (no three-wheeler class) | A | Total per direction as the primary metric; coarse class mapping; `rfdetr` without `[plus]` (`PROJECT_CONTEXT` §7.3, D3, D4) | Pipeline on an openly licensed clip **only if** one with clear terms is found; otherwise wait for the team clip | M01 | Day 2 |
| M4 | macOS setup path | A | Wheel limits recorded; team hardware recorded as 4 Windows (incl. M01) and 1 macOS; supported path must be named (`FEASIBILITY` §1, success criteria) | Record the Mac's chip and OS; pick pip, Homebrew or Docker | macOS member | Day 1 |
| M5 | Success-criteria wording | A | GEH on hourly flows; reproducibility scoped to OS/SUMO/machine class; completion per H1; baseline-relative goals (`PRODUCT_DISCOVERY` §6) | — | — | Done |
| M6 | Public repo licensing | P | Data licence duties recorded (`FEASIBILITY` §2) | **LICENSE deferred** to Day 3: all five members must agree. **Data `NOTICE` deferred** until the first derived data file is committed (no data is committed yet). **Protect `main`** (require a PR and one reviewer) | All (licence); M01 (protection) | Licence Day 3; protection Day 1 |
| L1 | Existing-solutions table uncited | A | No-novelty note added (`PRODUCT_DISCOVERY` §3) | Literature pass split by module owner (F-04 note) | M01, M02, M03 | Day 2 |
| L2 | Hard stop and extension scope missing | A | Header and §12 of `PROJECT_CONTEXT`: extension = calibration evaluation, report, presentation, fixes; no new modules | — | — | Done |
| L3 | `.gitignore` gaps; empty README | P | `.gitignore` now excludes `*.gz`, `*.part`, archive folders | **README deferred** to Stage 05, when actual setup steps exist | M04 | Stage 05 |
| L4 | `PROJECT_CONTEXT.md` too long for agents | D | Deferred to Stage 05: short `CLAUDE.md` linking to the context | Write `CLAUDE.md` | M01 | Stage 05 |
| E7 | `main` unprotected; no licence | — | Covered by M6 | — | — | — |

## 3. Approval conditions for closing Stage 01

| # | Condition | Status (2026-12-09) |
|---|---|---|
| C1 | B1 and B2 corrected in the documents | Done, pending member review |
| C2 | U1 text entered in the idea sheet before the deadline | Pending (M01, manual) |
| C3 | Collector running with integrity checks; VM primary and backup started | Bridge running and healthy at 11:50 UTC (20/20 slots, 0 rejected); VM and backup pending (M04, Day 1) |
| C4 | Lecturer message sent (H6) | Pending (M01, Day 1) |
| C5 | Claude Code access and machine survey reported by all members | Pending (all, Day 1) |
| C6 | Each member reviews the documents in their area and signs §6 | Pending |
| C7 | H-level items closed before the planning-package freeze (end of Day 3) | Open: H3 mapping, H5 rebalancing, H1/H2 protocol |

## 4. Day-7 feasibility gates (Wed 16 Dec)

A failed gate changes that module's **depth** through its fallback; it does not remove the module from the target.

| Module | Evidence required by Day 7 | If not met |
|---|---|---|
| Benchmark v1 (P0) | Revised network; 240 runs with entry-wait metrics and run status | Fewer seeds (documented); escalate as a P0 blocker |
| Benchmark v2 | v2 design fixed; v2 pilot runs valid; generation script works | RQ1 reported on v1 only |
| Surrogate (P0) | Baselines and RF trained and scored on validation | Re-plan within P0; no cut |
| OSM closures (P0) | Corridor network with ≥5 eligible closures; normal and closure runs through the runner | Fallback arterial area; SUMO-only estimates |
| Forecasting | Validation MAE/RMSE for ≥5 sensors at 3 horizons vs persistence | Single sensor |
| Calibration | Verified feed mapping; ≥4 fit days pass the threshold; pipeline tested on synthetic data | LargeST (if obtained and mapped), else labelled synthetic demo plus unmet real-data gate |
| CCTV | Counts and FPS on a permitted clip; manual counts for ≥1 interval | Total count, one direction; module reported blocked only if no permitted clip exists |
| GPS | M04's Porto subset and fixtures delivered (Day 2); M05's adapter aggregates them with fixture tests passing | Smaller subset |
| Full stack | One vertical slice: UI → API → SUMO job, plus one forecast view on real data | Re-plan integration; Streamlit only if the web frontend is a critical blocker (`PROJECT_CONTEXT` §9) |

## 5. Proposed workload rebalancing (for the planning package; members to confirm)

| Member | Proposed change | Effect |
|---|---|---|
| M01 | Keeps CV end to end **including its UI page**; co-drafts architecture with M04; literature for CV | Removes CV page from M05 |
| M02 | **Owns calibration** (protocol and runs); benchmark v1/v2 generation; literature for simulation/surrogates | Removes calibration protocol from M03 |
| M03 | Surrogate and forecasting models, ML protocol, evaluation; reviews calibration metrics | Narrower: two ML studies only |
| M04 | API, jobs, persistence, collector operations and feed mapping, sensor adapter, CI; builds the sensors data page; **GPS data preparation (Porto download outside the repo, licence record, bounded subset with row count and checksum, hand-checked fixture trajectories)**; reviews the GPS adapter | GPS adapter and view move to M05; data preparation stays with M04 |
| M05 | App shell, shared components, dashboard, scenario and evaluation pages, E2E tests; **GPS adapter** (cleaning and segment speed/travel-time aggregation of M04's subset, fixture tests) **and GPS view** (minimum depth, no map matching) | Fewer pages, one bounded data task |

Peer review rotates so M01 is not the only reviewer: M02↔M03, M04↔M05, and M01 reviewed by a different member each week.

## 6. Team approval checklist and sign-off

Each member checks the items below, at least those in their area, then records a decision in the sign-off table. A checked box means "I have reviewed this"; it does not mark a pending action as done (open actions are tracked in §3).

**Scope**
- [ ] The full expanded scope is kept: six-node benchmark v1 (v2 planned), ML surrogate, OSM closures, 15/30/60-min forecasting, calibration where data permits, CCTV counting, GPS analytics, sensors and the full-stack app (`PRODUCT_DISCOVERY` §5–6).
- [ ] Day-7 gates change a module's depth, never remove it (§4).
- [ ] Final idea text, 146 words (`PRODUCT_DISCOVERY` §1.1).

**Responsibilities**
- [ ] Proposed rebalancing (§5), including the GPS split: M04 prepares the data (Porto download, licence record, subset, checksum, fixtures); M05 builds the GPS adapter and view; M04 reviews the adapter.
- [ ] Peer review pairs M02↔M03 and M04↔M05; M01 reviewed by a different member each week.
- [ ] Owners of the Day 1–2 packages F-01 to F-08 (`FEASIBILITY` §7).

**Claude Code access and disclosure**
- [ ] Each member confirms Claude Code access (Q8), or records the tool they use instead in `docs/AI_USE.md`.
- [ ] AI-assisted work is logged in `docs/AI_USE.md`; no AI co-authors in Git commits.

**Hardware**
- [ ] Team: five machines, four Windows (including M01, verified) and one macOS. Each member reports RAM, GPU, free disk and Docker (F-07); the macOS member also reports the chip, macOS version and SUMO install path.

**Deadlines**

| When | Action | Owner |
|---|---|---|
| Before the 10 Dec idea deadline | Paste the final idea text into the sheet | M01 |
| Day 1, Thu 10 Dec | VM collector and backup instance; lecturer message; Claude Code access and machine survey; protect `main` | M04; M01; all; M01 |
| Day 2, Fri 11 Dec | Verified feed column mapping; Porto subset and fixtures to M05; corridor choice; literature pass | M04; M04; M02 + M03; M01, M02, M03 |
| Day 3, Sat 12 Dec | Completeness threshold; code licence; planning package signed off; H-level items closed (C7) | M02 + M03; all; all; all |
| Day 7, Wed 16 Dec | Day-7 feasibility gates (§4) | Module owners |
| Day 10, Sat 19 Dec | Calibration run on the 17–18 Dec hold-out | M02 |
| Day 11, Sun 20 Dec · Day 14, Wed 23 Dec | Feature freeze · sprint release | All |
| Fri 15 Jan 2027 | Hard stop (calibration evaluation, report, presentation and fixes only) | All |

**Remaining actions:** C2–C7 in §3, plus: M01 confirms which AI tool helped write `PROJECT_CONTEXT.md` v1.0 (`AI_USE.md`, first row), and M01 decides whether the repository stays public until the lecturer answers Q7.

**Sign-off.** Each member reviews `PRODUCT_DISCOVERY.md`, `FEASIBILITY_AND_DATA.md` and this record, at least the parts in their area, and records a decision here.

| Member | Reviewed on | Decision (approve / approve with comments / object) | Comments |
|---|---|---|---|
| M01 | | | |
| M02 | | | |
| M03 | | | |
| M04 | | | |
| M05 | | | |
