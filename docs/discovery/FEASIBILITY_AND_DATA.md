# TrafficTwin AI — Feasibility and Data (Stage 01)

**Date:** 2026-12-09 · **Status:** Evidence log plus plan for team approval
Everything marked **Verified** was observed directly in this session (commands and outputs below). **Unverified** items are explicitly flagged. No dataset licence is assumed beyond the text quoted.

---

## 1. Compute

| Machine | Spec (verified for M01 only) | Notes |
|---|---|---|
| M01 | i7-12650H 10C/16T · 15.7 GB RAM · RTX 4050 Laptop 6 GB (driver 621.47) · Win 11 · Python 3.11.9 · Node 24.13.1 · Docker 29.9.2 · ffmpeg 8.0.1 · gh 2.98 | **Only 11.2 GB free on C:**; keep data, venvs and Docker images on D: (34 GB free) |
| M02–M05 | 4 Windows, 1 macOS; some NVIDIA (reported by M01) | Day-1 checklist (§7). SUMO pip wheels for macOS are unverified, so test on the Mac on Day 1 |

## 2. Resource inventory

| Need | Resource | Status | Licence / terms | Key facts |
|---|---|---|---|---|
| Simulation | Eclipse SUMO **1.29.0** via `pip install eclipse-sumo` | **Verified** installed on Windows; `sumo`, `netconvert`, `duarouter`, `sumo-gui` present | EPL-2.0 (project licence; confirm in the report) | Ran 12 headless pilot runs (§3) |
| Forecast series | **PEMS-BAY CSV** — [Zenodo 5146275](https://zenodo.org/records/5146275) | **Verified** download (85.7 MB) and profile | **CC BY 4.0** (Zenodo record metadata) | 325 sensors · 2017-01-01 → 2017-06-30 · 5-min · **speed (mph) only, no flow** · one 1-h gap (DST) · 0.003% zeros · metadata has lat/lon, freeway, direction, abs postmile, lanes |
| Sensor locations | `PEMS-BAY-META.csv` (same record); also DCRNN `graph_sensor_locations_bay.csv` | **Verified** | as above; DCRNN code is MIT, data licence unstated there | Lets sensors be placed on an OSM network |
| Current flow+speed | Caltrans PeMS public feed `pems.dot.ca.gov/feeds/D4/Data/5min/` + `vds_config.xml` (8.9 MB) | **Verified** reachable without an account; **only ~7 files (~35 min) retained** | Caltrans Use Policy: information is "considered in the public domain… unless otherwise indicated"; no clause on automated download found | ~3,905 D4 stations per file; timestamps are **Pacific local time**; **282/325 PEMS-BAY sensors still report** |
| Historical PeMS UI | PeMS Clearinghouse | **Unavailable**: the page says "PeMS is being upgraded… does not replace the full PeMS interactive application or its historical reporting tools" | — | Do not plan on PeMS account downloads |
| Historical flow (fallback) | [LargeST](https://github.com/liuxu77/LargeST) on Kaggle (`liuxu77/largest`) | **Unverified** download/size; README read | **CC BY-NC 4.0** (non-commercial OK for academic use) | PeMS flow 2017–2021, 5-min, 8,600 CA sensors; metadata has lat/lng; free Kaggle account needed |
| GPS | [UCI Porto taxi](https://archive.ics.uci.edu/dataset/339/) | Page **verified**; not downloaded | **CC BY 4.0** | train.csv.zip 508.9 MB; 1.71 M trips, 442 taxis; POLYLINE = [lon, lat] every **15 s**; `TIMESTAMP` = trip start (Unix s); `MISSING_DATA` flag; `DAYTYPE` known to be wrong |
| CCTV | Team-recorded clip (D3) | To record | Owned by the team; raw video not published | Check university filming guidance first (Q3) |
| Detector / tracker | RF-DETR N/S/M + `supervision` | Licence from vendor pages; **not yet installed** | RF-DETR N/S/M/L **Apache-2.0**; other sizes use a Roboflow licence; `supervision` licence to confirm (expected MIT) | Ultralytics YOLO is **AGPL-3.0**, excluded by D4 |
| CV benchmark (optional) | AI City Challenge | Request form only; research-only; redistribution not permitted (2022 form) | Not pursued (D3) | — |
| Road geometry | OpenStreetMap via `netconvert` / OSM Web Wizard | Not yet tested | ODbL; attribution required | 2026 geometry vs 2017 sensor data (caveat for PEMS-BAY use) |

## 3. Spike S1: six-node SUMO pilot (verified)

`spikes/sumo_six_node/pilot.py`, SUMO 1.29.0, M01 laptop. Provisional geometry: 500 m main/shared edges at 50 km/h; detour A→C 300 m, C→D 500 m, D→B 300 m at 30 km/h; 1 lane; priority junctions. Poisson departures (`period="exp(λ)"`) over 900 s; run end 1,800 s; step 1 s; teleport 300 s. Closure = edge `AB` removed with `netconvert --remove-edges.explicit`. Raw CSV: `spikes/sumo_six_node/results/pilot_2026-12-09_sumo1.29.0.csv`.

| Demand (veh/h) | Closure | Mean speed km/h (seeds 1, 2) | Mean time loss s | Completion | Via detour |
|---|---|---|---|---|---|
| 300 | 0 | 43.84, 43.39 | 14.6, 13.3 | 1.0, 1.0 | 0% |
| 300 | 1 | 29.46, 29.33 | 49.8, 46.2 | 1.0, 1.0 | 100% |
| 800 | 0 | 41.83, 41.00 | 21.5, 22.3 | 1.0, 1.0 | 0% |
| 800 | 1 | 27.46, 25.77 | 70.0, 84.8 | 1.0, 1.0 | 100% |
| 1400 | 0 | 39.31, 38.13 | 28.9, 31.8 | 1.0, 1.0 | 0% |
| 1400 | 1 | 20.63, 19.57 | 162.9, 178.4 | 1.0, 1.0 | 100% |

**Findings:**
1. **Feasible and fast:** 12/12 runs OK, 0 teleports, **0.18–0.37 s per run**. The full 240-run dataset should take minutes, not hours (extrapolated, not measured).
2. **Closure enforced:** 0% of trips use the detour when open, 100% when closed.
3. **Signal:** the closure effect is strong; the normal-state demand effect is modest but monotonic.
4. **Problem: `completion_rate` = 1.0 in every run**, so this target carries no information at these settings. M02 must revise before freeze, for example by adding a capacity bottleneck on the detour, a shorter run limit, or extending demand beyond detour capacity. Re-pilot afterwards.
5. **Seed variance in loaded vehicles** (196 vs 229 at 800 veh/h) shows that requested ≠ realised demand. Compute completion per run from loaded/requested counts.
6. Removing the edge is fine for the benchmark. For the OSM corridor, close edges in a way that keeps edge IDs stable (lane permissions or a rerouter); M02 to verify.
7. "Mean speed" here = trip-weighted mean of routeLength/duration over completed trips. The ML protocol must fix this definition.

## 4. Spike S2: PeMS feed archiving (verified)

`spikes/pems_feed_collector/collect.py` (stdlib only). A one-shot test archived 7 files (~40 KB gzip each); a rerun saved 0, so it is idempotent. Projected about **12 MB/day** for District 4 (extrapolated). **Open issue:** the data rows (e.g. `400001,70,.0107,65.4,18.55,.3,65.4,,0,50,0`) do **not** match the documented station-level field list (district, freeway, direction, etc. are absent). M04 must confirm the column mapping against `vds_config.xml` and the published spec before any metric is derived.

## 5. Matched-data plan (Bay Area corridor workspace)

```text
PEMS-BAY 2017 speed  ──► forecasting train/val/test (chronological)      [RQ2]
Archived feed Dec 2026 (flow+speed, same sensor IDs) ──► calibration fit days / held-out days  [RQ4]
OSM 2026 corridor ──► SUMO network ──► closures, normal vs closure runs   [P0 closures]
LargeST 2017 flow (fallback) ──► calibration if the archive is too short/gappy
```

- Calibration uses **current** feed data with **current** OSM geometry (same site, same period). PEMS-BAY is used for forecasting, not calibration.
- **Earliest calibration-ready date:** with collection from Day 1 (Dec 10), about 7 fit days plus 3 held-out days are available by about Dec 20 (projected). Use weekday-only intervals if weekends differ.
- Optional extra (not committed): test the 2017-trained forecaster on archived Dec 2026 data as a distribution-shift check. Label it clearly.

## 6. Risks and fallbacks

| Risk | Likelihood / impact | Mitigation and fallback |
|---|---|---|
| Collector starts late or has gaps | M / H | Start Day 1; until the VM is up, run `collect.py` on any always-on machine as a bridge; log gaps; fall back to LargeST |
| Feed format undocumented or changes during the upgrade | M / M | Verify mapping Day 1; archive raw files unchanged; parse downstream |
| LargeST too large to download | M / L | Fetch only the needed year and filter sensors; fallback = labelled synthetic calibration demo |
| Completion target uninformative (seen in the pilot) | H / M | Revise the network on Day 2 and re-pilot before freeze |
| Six-node surrogate speedup trivial (sub-second SUMO) | H / L | Report honestly; argue latency on the OSM corridor if measured |
| Corridor closure lacks a realistic detour or arterial demand | M / M | Pick a corridor with parallel arterials; label arterial demand as assumed |
| CCTV filming permission or ethics | L–M / M | Check guidance (Q3); film from a public place; publish only aggregates and redacted frames |
| RF-DETR slow on CPU-only machines | M / L | Process on M01's GPU; short clip; record FPS for both |
| macOS member cannot run SUMO/Docker | M / M | Day-1 install test; pair on a Windows machine |
| M01 C: drive nearly full (11 GB free) | M / M | Everything on D:; exclude raw data from Git |
| 14-day plan slips | M / H | Dec 23 target; hard stop Jan 15; cut order from `PROJECT_CONTEXT.md` §12.2 |

## 7. Day 1–2 feasibility packages (start Dec 10; parallel, no contract dependency)

| ID | Owner | Task | Done when |
|---|---|---|---|
| F-01 | M04 | Deploy `collect.py` on a free VM (cron every 5 min, D4); bridge on an always-on PC until it runs | Log shows continuous saves for ≥2 h; gap log in place |
| F-02 | M04 | Confirm feed column mapping vs `vds_config.xml`/spec; profile Porto zip and extract a 1-week subset | Field table in this doc; subset row count and checksum |
| F-03 | M02 | Re-run `pilot.py`; propose network revision so completion varies; OSM import spike for SR-87 and a US-101 segment | Re-pilot CSV; both nets build; a detour exists for ≥1 closure each |
| F-04 | M03 | Choose ≥5 corridor sensors; persistence and seasonal baselines on the **validation slice only**; literature pass for §3 of the discovery doc | Baseline table (val); citations list |
| F-05 | M01 | Record a 2–5 min clip (after Q3); RF-DETR-N + ByteTrack + line zone spike; FPS on GPU/CPU | Annotated output + counts + FPS logged |
| F-06 | M05 | Wireframes for the primary journey and the workspace/provenance labels; frontend starter spike (throwaway) | Wireframes reviewed by M04 for API needs |
| F-07 | All | Report OS, RAM, GPU, free disk, Docker; install SUMO via pip and run `pilot.py` | 5/5 machines reported; failures noted |
| F-08 | M01 | Paste updated idea text into the sheet (manual); ask the lecturer about rubric and AI policy | Sheet updated; questions sent |

### Reproduce the spikes

```bash
python -m venv .venv && .venv/Scripts/python -m pip install eclipse-sumo   # macOS/Linux: .venv/bin/python
.venv/Scripts/python spikes/sumo_six_node/pilot.py --out <scratch_dir>
python spikes/pems_feed_collector/collect.py --out <archive_dir> --district 4 --once
```
