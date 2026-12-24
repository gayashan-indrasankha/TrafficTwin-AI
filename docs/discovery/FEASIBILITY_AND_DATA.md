# TrafficTwin AI — Feasibility and Data (Stage 01)

**Version:** 1.2 (timeline revised to 25 January 2027) · **Date:** 2026-12-11 · **Status:** Evidence log and plan; signed by all five members (2026-12-11)
**Verified** = observed directly (commands and outputs below, or re-checked in [`INDEPENDENT_REVIEW.md`](INDEPENDENT_REVIEW.md) §2). **Unverified** items are flagged. No dataset licence is assumed beyond the text quoted.

---

## 1. Compute

| Machine | Spec | Notes |
|---|---|---|
| Gayashan (verified) | i7-12650H 10C/16T · 15.7 GB RAM · RTX 4050 Laptop 6 GB · Win 11 · Python 3.11.9 · Node 24.13.1 · Docker 29.9.2 · ffmpeg 8.0.1 | **Only 11.2 GB free on C:**; keep data, environments and Docker images on D: |
| Hesara (Laptop) | Ryzen5-5600H 6C/12T · 8 GB RAM  · Radeon Integrated Graphics · Win 10 · Docker Installed | 30+ GB free disk |
| Hesara (Desktop) | i5-10400 6C/12T · 16 GB RAM · RX 6600 XT 8 GB · Win 10 · Docker Not Installed Yet | 40+ GB free disk |
| Pasindu | i3-1115G4 2C/4T · 16 GB RAM (15.75 GB usable) · Intel UHD Graphics · Win 10 Home · Python 3.11.9 · Node 24.15.0 · Docker 29.9.3 | C: 18.44 GB free · D: 274.01 GB free |
| Yasith (Laptop) | i5-12450H 8C/12T · 16 GB RAM · RTX 2050 Laptop · Win 11 · Docker Not Installed | 30+ GB free disk |
| Lasal (Laptop) | MacBook Air · Apple M2 (arm64, 8-core CPU) · 16 GB RAM · integrated 8-core GPU · macOS 26.4 · Docker Desktop installed (CLI 29.7.2) | ~23 GiB free disk |

**Team total:** five members; six known/reported machines, five Windows and one macOS (Hesara has two Windows machines). Details other than Gayashan's are self-reported. Lasal uses the Apple silicon Mac listed above for SUMO. Pasindu's OS, CPU and RAM were added on 2026-12-25 (reported by Gayashan).

**macOS (verified, review E4):** `eclipse-sumo` 1.29.0 wheels exist for win_amd64, manylinux x86_64/aarch64 and **macOS 15 arm64 only**. An Intel Mac, or macOS older than 15, cannot `pip install` SUMO: it needs Homebrew or Docker on Linux. F-07 records the Mac's chip and OS version and names the supported path.

## 2. Resource inventory

| Need | Resource | Status | Licence / terms | Key facts |
|---|---|---|---|---|
| Simulation | Eclipse SUMO 1.29.0 via `pip install eclipse-sumo` | **Verified** on Windows; `sumo`, `netconvert`, `duarouter`, `sumo-gui` present | EPL-2.0 (confirm in report) | Pilot runs in §3 |
| Forecast series | **PEMS-BAY CSV**, [Zenodo 5146275](https://zenodo.org/records/5146275) | **Verified** download (85.7 MB) and profile | **CC BY 4.0** (attribution required) | 325 sensors · 2017-01-01 → 2017-06-30 · 5-min · **speed (mph) only** · one 1-h DST gap · metadata with lat/lon, freeway, direction, postmile, lanes |
| Current flow + speed | Caltrans PeMS feed `pems.dot.ca.gov/feeds/D4/Data/5min/` + `vds_config.xml` | **Verified** reachable without an account; **~35 min retention** (re-confirmed, E3) | Caltrans Use Policy: "considered in the public domain… unless otherwise indicated" | Header line (Pacific local timestamp) + 3,905 rows × 11 fields; 282/325 PEMS-BAY sensors still report; **column meanings unverified** (§4) |
| Historical PeMS tools | PeMS Clearinghouse | **Unavailable** during the PeMS upgrade | — | Not planned on |
| Historical flow (fallback) | [LargeST](https://github.com/liuxu77/LargeST) (Kaggle `liuxu77/largest`) | README read; **download not tested** | **CC BY-NC 4.0**: derivatives must not be committed under a permissive licence | PeMS flow 2017–2021, 5-min, sensor lat/lng; Kaggle account needed |
| GPS | [UCI Porto taxi](https://archive.ics.uci.edu/dataset/339/) | Page verified; not downloaded | **CC BY 4.0** | 509 MB zip; 1.71 M trips; [lon, lat] every 15 s; `DAYTYPE` known to be wrong |
| CCTV | Team-recorded clip | Blocked on filming check (Q3) | Team-owned; raw video not published | Pipeline may start on an openly licensed clip with clear terms |
| Detector / tracker | `rfdetr` (N/S/M) + `supervision` | Licences **verified** (E5); not installed | `rfdetr` **Apache-2.0** for N/S/M/L; `[plus]` sizes are **PML 1.0**, so pin without `[plus]`; `supervision` **MIT** | Ultralytics YOLO (AGPL-3.0) excluded; COCO classes have no three-wheeler |
| Road geometry | OpenStreetMap via `netconvert` | Not yet tested | **ODbL**: attribution and share-alike for derived `.net.xml` | 2026 map vs 2017 sensors matters only for PEMS-BAY, not calibration |

## 3. Spike S1: six-node SUMO pilot (verified)

`spikes/sumo_six_node/pilot.py`, SUMO 1.29.0, Gayashan's laptop. Provisional network: 500 m main edges at 50 km/h; detour A→C 300 m, C→D 500 m, D→B 300 m at 30 km/h; 1 lane; priority junctions. Poisson departures over 900 s; run end 1,800 s; step 1 s; teleport 300 s. Closure = edge `AB` removed. Raw CSV: `spikes/sumo_six_node/results/pilot_2026-12-09_sumo1.29.0.csv`.

| Demand (veh/h) | Closure | Mean speed km/h (seeds 1, 2) | Mean time loss s | Completion | Via detour |
|---|---|---|---|---|---|
| 300 | 0 | 43.84, 43.39 | 14.6, 13.3 | 1.0, 1.0 | 0% |
| 300 | 1 | 29.46, 29.33 | 49.8, 46.2 | 1.0, 1.0 | 100% |
| 800 | 0 | 41.83, 41.00 | 21.5, 22.3 | 1.0, 1.0 | 0% |
| 800 | 1 | 27.46, 25.77 | 70.0, 84.8 | 1.0, 1.0 | 100% |
| 1400 | 0 | 39.31, 38.13 | 28.9, 31.8 | 1.0, 1.0 | 0% |
| 1400 | 1 | 20.63, 19.57 | 162.9, 178.4 | 1.0, 1.0 | 100% |

**Findings:**
1. **Feasible and fast:** 12/12 runs OK, 0 teleports, **0.18–0.64 s per run** across two sessions. Metrics are identical across re-runs on the same machine and SUMO version (E1).
2. **Closure enforced:** 0% detour use when open, 100% when closed.
3. **Signal:** the closure effect is strong; the normal-state demand effect is modest but monotonic.
4. **Completion = 1.0 in every run**, so it carries no information yet. Lasal revises the network (bottleneck, run limit or demand range) and re-pilots before freeze.
5. **Entry wait is missing from time loss** (H1). At 1400 veh/h, seed 1, mean `departDelay` is 42.2 s (max 106.6 s) under closure and 1.8 s when open. Delay and journey targets are therefore redefined:

   | Metric (per vehicle) | Definition |
   |---|---|
   | `entry_wait_s` | SUMO `departDelay`: time from desired departure until the vehicle enters the network |
   | `time_loss_s` | SUMO `timeLoss`: in-network time lost to driving below ideal speed |
   | `total_delay_s` | `entry_wait_s` + `time_loss_s` |
   | `total_journey_time_s` | `entry_wait_s` + `duration` (desired departure to arrival) |
   | `completion_rate` (per run) | arrived / loaded; requested stays the nominal demand rate |

   Scenario values are means over arrived vehicles. Unfinished trips are written with `--tripinfo-output.write-unfinished` and reported separately, never dropped. Final definitions go into `docs/research/ML_PROTOCOL.md`.
6. **Seed variance in loaded vehicles** (196 vs 229 at 800 veh/h): requested ≠ realised demand.
7. **Baselines are strong on v1:** a constant per closure state gives 2.64 km/h speed MAE in-sample on the pilot (re-computed 2026-12-09). Hence baseline-relative goals and benchmark v2 (H2).
8. For the OSM corridor, close edges in a way that keeps edge IDs stable (lane permissions or a rerouter); Lasal to verify.

## 4. Spike S2: PeMS feed archiving (verified, upgraded 2026-12-09)

`spikes/pems_feed_collector/collect.py` v0.2 (standard library only) addresses H4:
- **Raw preservation:** files are stored byte-for-byte (gzipped). No column meaning is assigned.
- **Structural validation before acceptance:** header timestamp equals the file-name timestamp; at least 3,500 data rows; equal field count on every row; integer first field; no duplicate IDs; length equals `Content-Length`.
- **Atomic writes** (temp file + rename) and **no duplicates** (an accepted file is never re-downloaded).
- **Rejected files** are kept raw under `_rejected/` and fetched again while still listed.
- **Per-day `manifest.csv`:** SHA-256, bytes, rows, fields, fetch time, collector ID.
- **`--report`** writes `completeness.csv`: expected vs present 5-minute slots per Pacific day, with the missing slot times.
- **Backup:** a second instance with a different `--id` on another machine; archives merge by file name, comparing SHA-256.

**Tests run (2026-12-09):** a live run accepted 7/7 files and a rerun accepted 0 (no duplicates). The report showed 100% of slots in the collected range. Six validation cases (good, truncated, length mismatch, wrong header, ragged row, duplicate ID) were accepted or rejected as expected.

**Bridge collection** runs on Gayashan's laptop, first started **2026-12-09 10:44 UTC (02:44 PT)**, ID `m01-laptop-bridge`, writing outside the repository to `D:\TrafficTwin-data\pems_archive`. It stops if the laptop sleeps or the Claude Code session ends, so it is a bridge only; F-01 moves collection to the VM.

**Health check (2026-12-09 11:50 UTC):** process running; 20 files for 9 Dec PT covering 02:00–03:35 PT (the first fetch picked up the ~35 min still listed); 20/20 slots present in that range, 0 rejected; every file 3,905 rows × 11 fields; 35 GB free on D:.

**Interruption (9–10 Dec):** the bridge was stopped after its 13:57 UTC save on 9 Dec because the laptop ran low on memory. It was restarted on 10 Dec at 09:24 UTC as `gayashan-laptop-bridge`. The 00:00–00:35 PT files of 10 Dec (8 files) were lost. The collector stopped again after 09:54 UTC, when the Claude Code session closed, and was restarted at 14:18 UTC, recovering files from 05:35 PT. It stopped again after 14:58 UTC (low memory), ran from about 15:31 to 15:58 UTC, and was not running when checked at 18:45 UTC. At least 54 files of 10 Dec PT are lost in total, so that day can reach at most 234/288 (81.3%) and cannot be a fit day. 11 Dec PT starts at 13:30 Colombo on 11 Dec; a collector that does not depend on a laptop session is needed before then.

**Column meanings are unverified.** The review's profile (E3) is an inference, kept here only as a hypothesis for F-02 to confirm or reject: col 2 ≈ flow per 5 min, col 3 ≈ occupancy, col 4/col 7 ≈ speed (mph), col 5/col 6 ≈ VMT/VHT, col 8 empty, col 11 ≈ % observed (0–100). In one file, 41% of rows had no speed and 18% no flow. Nothing downstream may rely on these until F-02 records a verified mapping with its source.

### TT-004 archive status (24 Dec 2026)

**No complete days were saved.** The laptop checks above document partial
Pacific days on 9 Dec (20 slots confirmed, final total unknown) and 10 Dec
(at most 234 of 288 slots). Hesara never ran a VM or backup collector.
The [planned fit days](../planning/IMPLEMENTATION_PLAN.md) were missed.

On 24 Dec, Gayashan confirmed the team deliberately kept the live collector
stopped after the laptop interruptions. [Decision D2](../requirements/PRD.md)
replaces C3 with historical LargeST data for forecasting and calibration.
Retain all existing files outside Git. The collection schedule below is historical.

## 5. Matched-data plan and calibration schedule (revised 2026-12-10)

```text
PEMS-BAY 2017 speed ──► forecasting train/val/test (chronological)                  [RQ2]
Archived feed Dec 2026 – Jan 2027 (same sensor IDs) ──► fit days / held-out days + held-out detector [RQ4]
OSM 2026 corridor ──► SUMO network ──► closures, normal vs closure runs              [P0]
LargeST 2017 flow (fallback) ──► calibration if the archive fails the thresholds below
```

Forecasting and simulation are linked by **geography only**: speed forecasts do not drive SUMO demand.

| Window (Pacific dates) | Use | Data complete (Colombo time) |
|---|---|---|
| Wed 9 and Thu 10 Dec (partial) | Pipeline testing only: both below the 95% day threshold (§4) | 11 Dec 13:30 |
| Fri 11, Mon 14 – Fri 18 Dec | **Fit** (6 weekdays; at least 4 must pass the threshold) | 19 Dec 13:30 |
| 21 Dec – 1 Jan | Holiday traffic, atypical: not used for fit or hold-out | — |
| Tue 5 – Fri 8 Jan 2027 | **Temporal hold-out** (at least 2 must pass) | **9 Jan 13:30** |
| Mon 11 – Wed 13 Jan | Spare hold-out days, used only to replace failed 5–8 Jan days | 14 Jan 13:30 |
| Same windows, ≥1 detector not used in fitting | **Spatial hold-out** | as above |

- **Contingency, fixed in advance:** if fewer than 2 January days pass, fit on 11–16 Dec and hold out 17–18 Dec instead. The choice depends only on file completeness, never on results.
- **December to January shift:** traffic may differ after the holidays. Report it as a limitation; do not re-fit on January data.
- **Before 9 Jan:** build and test the calibration pipeline on fit days or a synthetic reference. **9–14 Jan:** run it on the real hold-out; record results before the 17 January freeze.
- **Fitted vs evaluated:** fit demand/route parameters to counts on fit days; evaluate counts and speeds on held-out days and detectors. Never report count error on the counts used to build demand.
- **GEH** is computed on hourly flows (5-minute counts aggregated first).
- **Proposed completeness threshold (needs approval by Lasal + Yasith):** a day counts only if at least 95% of its 288 files are present. A selected station counts only if at least 90% of its intervals have non-empty values in the **verified** flow and speed columns. Days and stations below threshold are excluded and reported, never imputed.
- **No calibration claim** unless the mapping is verified (F-02) and the threshold is met. Otherwise apply the D2 fallback order: LargeST, then a labelled synthetic recovery demo with an unmet real-data gate.

## 6. Risks and fallbacks

| Risk | Likelihood / impact | Mitigation and fallback |
|---|---|---|
| Collector gaps or late VM | H / H | Already happened repeatedly on the laptop bridge (9–10 Dec). VM before 11 Dec 13:30 Colombo, then a backup instance; daily `--report`; LargeST fallback |
| Feed format changes during the PeMS upgrade | M / M | Raw files archived unchanged; validation rejects structural changes and logs them |
| Feed columns cannot be verified | M / H | 3 January gate: LargeST, else synthetic calibration demo |
| Not enough complete fit/hold-out days | M / H | Threshold reported per day; spare January days and a contingency split fixed in advance (§5); LargeST |
| LargeST too large to download | M / L | Fetch only the needed year and sensors |
| Completion target uninformative | H / M | Network revision and re-pilot before freeze |
| v1 surrogate trivially beaten by baselines | H / M | Baseline-relative goals; benchmark v2 |
| Corridor lacks a realistic detour or ramp coverage | M / M | Explicit corridor criteria (Q5); fallback: small arterial area in the same region |
| CCTV filming permission, or class bias (three-wheelers) | M / M | Filming check first; total per direction as the primary metric |
| Mac cannot pip-install SUMO | M / M | Name the supported path (Homebrew or Docker) |
| Rubric published late or weighted differently than assumed (AI tools and public repo: allowed, 2026-12-10) | M / M | Check scope and report plan against the rubric once it is shared |
| Gayashan C: drive nearly full (11 GB free) | M / M | Data and environments on D:; raw data outside Git |
| Individual ML experiments exceed available hours (1–2 h/day reported by Hesara and Yasith) | M / H | Work spread to 17 January; weekly checkpoints; per-member fallbacks (`APPROVAL_RECORD.md` §5); shared evaluation code (Yasith) |
| Short feed history for flow forecasting (RQ5) | H / M | Frame as short-history evidence; LargeST alternative; agreed fallback experiment |
| Annotation time for detector fine-tuning | M / M | Small frame sample; 3 January go/no-go; fallback surrogate experiment |
| Plan slips over the holidays or other coursework | M / H | Weekly checkpoints; 3 January gates; cut order (`PROJECT_CONTEXT.md` §12.2); the 17 January freeze leaves 8 days before the deadline |

## 7. First feasibility packages (10–20 Dec; no contract dependency)

Due by 13 Dec: F-07 and F-08, plus F-01 (ideally before 11 Dec 13:30 Colombo). The others are due by 20 Dec.

| ID | Owner | Task | Done when |
|---|---|---|---|
| F-01 | Hesara | Move collection to a free VM (as a continuously running service, District 4, `--id vm-primary`); run a backup instance on a second machine; daily `--report` | 24 h of VM files with a completeness report; backup running; gap log |
| F-02 | Hesara | Verify the feed column mapping from official documentation or `vds_config.xml`; parse the header as Pacific local time; define station-quality filters. | Mapping table with its source |
| F-03 | Lasal | Re-pilot with entry-wait metrics and a network revision so completion varies; OSM import spike for SR-87 and a US-101 segment; state what calibration fits and what it evaluates | Re-pilot CSV; both networks build; detour for ≥1 closure each; fit/evaluate statement; fallback area named |
| F-04 | Yasith | Pick ≥5 corridor sensors; persistence and seasonal baselines on the **validation slice only**; literature pass for forecasting | Validation baseline table; citations |
| F-05 | Gayashan | Filming check (Q3); RF-DETR-N + ByteTrack + line-zone spike on an openly licensed clip or the team's clip; choose an open-source annotation tool (check its licence) and check that RF-DETR fine-tuning fits the 6 GB GPU | Counts and FPS on GPU and CPU, clip licence recorded; fine-tuning feasibility noted |
| F-06 | Pasindu | Download Porto outside the repo, record its licence, extract a bounded subset and 3–5 hand-checked fixture trajectories; first EDA; wireframes for the primary journey, workspaces and provenance labels | Subset row count and checksum; fixtures; wireframes reviewed by Hesara for API needs |
| F-07 | All | Report OS, chip, RAM, GPU, free disk, Docker and available hours per day; confirm AI-tool access (Claude Code for Gayashan, Codex for Lasal, Yasith, Hesara and Pasindu); install SUMO and run the pilot | 5/5 reports; supported macOS path named |
| F-08 | Gayashan | Paste the final idea text (manual). Lecturer questions answered 2026-12-10 (`APPROVAL_RECORD.md` §1b) | **Done 2026-12-10** (sheet update reported by Gayashan) |

Literature: each member covers their own method (Gayashan CV, Lasal simulation and surrogates, Yasith forecasting, Hesara flow forecasting and calibration, Pasindu GPS travel time).

### Reproduce the spikes

```bash
python -m venv .venv && .venv/Scripts/python -m pip install eclipse-sumo   # macOS/Linux: .venv/bin/python
.venv/Scripts/python spikes/sumo_six_node/pilot.py --out <scratch_dir>
python spikes/pems_feed_collector/collect.py --out <archive_dir_outside_repo> --district 4 --id <name>
python spikes/pems_feed_collector/collect.py --out <archive_dir_outside_repo> --report
```
