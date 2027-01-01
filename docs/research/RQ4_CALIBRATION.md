# RQ4 — SR-87 hourly count calibration

TT-043 (TA-47). These are **simulated** hourly station counts compared with **observed**
LargeST 2019 counts. This is a bounded check of hourly demand calibration on SR-87
northbound, San José. It does not validate journey times, closures, live traffic, or a
real-world route share.

## Data and fixed design

- [LargeST source and licence](../../data/manifests/largest.md) and [data manifest](../../data/manifests/largest.json).
  The recorded source is CC BY-NC 4.0. TT-040 Parquet was regenerated from the
  checksum-verified source. Raw data and per-station-hour observations remain external.
- [Approved protocol §9.3](ML_PROTOCOL.md#93-rq4--sr-87-hourly-calibration-tt-028-ta-43).
  The station mapping regenerated exactly from the LargeST metadata. The matched network
  is `sr87-n-v1` and the normalized network SHA-256 is recorded in the fit freeze.
- Fit on 3–7 June 2019 and evaluate on 10–14 June 2019. Use 07:00, 08:00, 16:00 and
  17:00 Pacific hour starts. Both weeks retained all five weekdays. Each weekday
  had 40 of 40 eligible primary bins and each of ten stations had 20 of 20 per week.
  No primary bins were excluded. The fit cohort contains 48 five-minute slots in
  sustained zero runs. They remained in scope. The holdout primary cohort had zero
  such slots. Station 400654 never contributed to coverage day selection or fitting.
- Run all 45 scenarios with SUMO 1.29.0, base 3,000 vehicles/hour, five fixed
  multipliers (0.5, 0.75, 1, 1.25, 1.5), three shares (0%, 2.5%, 5%) and seeds 17–19.
  Average the three counts before comparison. Each hour starts empty and uses the
  same 3,600-second detector window. The baseline uses multiplier 1 and zero bypass.

## Synthetic recovery

The zero-bypass seed-averaged counts at known multiplier **1.25** were used as the
synthetic reference. The search recovered **1.25** with synthetic MAE **0**.
The reference reuses the simulator and seeds. This is a deterministic search sanity
check. See [synthetic evidence](../../artifacts/calibration/synthetic_recovery.json).

## Grid and fit

All 45 simulated runs loaded every requested vehicle, produced complete detector
intervals and recorded zero teleports. At station 404453 the zero-bypass counts
were 5.27–6.24% below requested demand. Across the whole grid, 81–418 trips were
unfinished, completed trips had mean entry waits of 0–0.0454 s per run, and there
were 0–92 completed bypass trips per run. The longest recorded final-step lane
queue was 480.69 m (lane `32837584_2`, 4,500 veh/h, 5% bypass, seed 18).
These queues can affect downstream counts even in runs with zero teleports.

The frozen winner uses multiplier **1.25** at all four clock hours (3,750
requested vehicles/hour) and **5% bypass**. Its fit MAE was 797.22 vehicles per
station-hour. The winner uses the upper edge of the approved bypass grid, so no
conclusion is drawn about shares beyond that grid. The holdout report was produced
after writing the frozen input hashes, mapping, eligibility decisions, and parameters.
See the [grid runs](../../artifacts/calibration/grid.json),
[pre-fit diagnostics](../../artifacts/calibration/pre-fit-diagnostics.json),
[fit scores](../../artifacts/calibration/fit-scores.json), and
[fit freeze](../../artifacts/calibration/fit-freeze.json).

## Held-out results

MAE and RMSE are in vehicles per station-hour. GEH is the mean of the paired
hourly GEH values. Each row compares both settings on the same observed bins.

| Held-out comparison | Station-hours | MAE, baseline → calibrated | RMSE, baseline → calibrated | Mean GEH, baseline → calibrated |
|---|---:|---:|---:|---:|
| Temporal holdout, ten fitting stations | 200 | 860.95 → 635.99 | 1,031.39 → 874.16 | 15.04 → 11.07 |
| Spatial holdout, station 400654 | 20 | 698.00 → 615.10 | 906.04 → 638.84 | 11.87 → 10.39 |
| Temporal sensitivity without 400178 and 404452 | 160 | 874.30 → 504.71 | 1,059.05 → 710.20 | 14.72 → 8.24 |

Temporal MAE fell by 26.1% on this holdout. Absolute errors remain large.
The eight-station sensitivity view reuses frozen predictions without reselection.
After calibration, pooled held-out MAE at the two lane-mismatch stations (400178 and 404452) rose from 807.55 to 1,161.13 vehicles per station-hour.
The two excluded sensors report two lanes while the newer OSM network maps three.
The primary analysis keeps them with no scaling. Empty starts, missing ramp demand,
and the difference between the 2019 observations and the later network make the
fitted parameters model-specific. The spatial check covers one station and five
weekdays. These results should not be extrapolated to other periods or corridors.

See the contract-validated [CalibrationResult](../../artifacts/calibration/calibration-result.json),
[held-out breakdown](../../artifacts/calibration/holdout-analysis.json), and
[coverage](../../artifacts/calibration/holdout-coverage.json).

## Local reproduction

Use the external SR-87 archive (`sr87/network.net.xml`) and a verified TT-040
LargeST Parquet export. Use a fresh external evidence directory. Run the stages
in order with `python -m simulation.calibration.fit STAGE --data EXTERNAL_DATA
--output EXTERNAL_EVIDENCE`, replacing STAGE with `synthetic`, `grid`, `fit`,
or `holdout`. Supply `--observations EXTERNAL_PARQUET` if the export is outside
`EXTERNAL_DATA/sensors`. Inspect the grid and freeze before any holdout run.
The holdout stage reserves a marker before reading holdout observations and
refuses a second evaluation in the same evidence directory. Use the saved
aggregate artifacts for retrospective checks.

The byte hashes linking this run's grid and freeze were recorded on the local
Windows files with CRLF line endings. Git stores these JSON files with LF.
Use the corresponding CRLF bytes if verifying those two links from a Git checkout.
