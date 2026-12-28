# SR-87 northbound five-minute flow forecasts

**RQ5 · Hesara · rq5-direct-v1 · 28 December 2026 · forecast_replay**

At each of 11 stations the model forecasts vehicles across all lanes in
one five-minute interval starting 15, 30 or 60 minutes after the latest
available reading. Use for historical Bay Area replay only. No live feed,
other corridors, causal effects or incident response were evaluated.

## One held-out replay

November–December 2019. Each score pair below is **MAE / RMSE** in vehicles
per five minutes. Each eligible station-time pair counts equally. Bold
baselines were chosen on validation. All three models achieved lower
pooled test MAE than their preselected references.

| Ahead | Rows | Model | Persistence | All-days mean | Day-type mean |
|---|---:|---:|---:|---:|---:|
| 15 min | 192,344 | 17.04 / 26.21 | **23.13 / 34.25** | 42.18 / 62.42 | 35.33 / 54.44 |
| 30 min | 192,278 | 18.76 / 29.20 | **27.44 / 40.83** | 42.20 / 62.44 | 35.34 / 54.45 |
| 60 min | 192,146 | 21.00 / 32.92 | 37.23 / 54.21 | 42.24 / 62.48 | **35.36 / 54.48** |

The paired 95% bootstrap intervals for model MAE minus reference MAE were
[−6.71, −5.40], [−9.74, −7.53] and [−18.11, −11.29] respectively.
We resampled seven-day circular blocks of Pacific target dates 2,000 times
with seed 42, keeping stations together and weighting by row count. These
intervals are exploratory given only 61 days and overlapping windows.

## Selection and data

[LargeST v1](../../data/manifests/largest.md), Xu Liu et al., CC BY-NC 4.0.
See the [manifest](../../data/manifests/largest.json) for checksum and
UTC bounds. Training used January–August 2019. September–October validation
selected one direct model per horizon by MAE then RMSE then forest.
The [training plan](RQ5_TRAINING.md) specifies all features and settings.
Models share data across stations. Random forests average trees, while
histogram boosting fits successive corrections. Both capture interactions
between recent counts, station and calendar. No refitting after selection.

| Validation MAE | Forest depth 12 | Forest depth 18 | Boosting 31 leaves | Boosting 63 leaves |
|---|---:|---:|---:|---:|
| 15 min | 17.80 | 17.35 | 17.20 | **16.81** |
| 30 min | 19.35 | 18.75 | 18.90 | **18.55** |
| 60 min | 21.75 | **20.84** | 21.48 | 20.95 |

The 60-minute forest won on MAE despite boosting's slightly lower
validation RMSE. [Selection](../../artifacts/forecast_flow/selection.json)
records all trials, fit counts, versions and external model SHA-256 digests.
[Freeze](../../artifacts/forecast_flow/freeze.json) records commit
`0a887f8430e8c6d38a65558c49ec3d5a3e31015f` and the frozen files.

## Station errors

Test MAE for the selected models, including recorded zeros.

| Station | 15 min | 30 min | 60 min |
|---|---:|---:|---:|
| 401129 | 17.93 | 19.02 | 20.51 |
| 401957 | 19.86 | 20.67 | 21.83 |
| 404451 | 16.10 | 17.21 | 18.45 |
| 400178 | 12.18 | 13.21 | 14.47 |
| 401567 | 18.92 | 21.22 | 25.16 |
| 404452 | 13.59 | 16.12 | 17.95 |
| 401597 | 13.44 | 15.04 | 17.36 |
| 400418 | 15.90 | 16.87 | 18.09 |
| 400654 | 16.47 | 17.49 | 18.63 |
| 400664 | 17.41 | 18.82 | 21.26 |
| 404453 | 25.68 | 30.67 | 37.30 |

At **401129** and **401957**, excluding sustained zeros on validation,
the 15-minute day-type means beat persistence (23.07 vs 25.63 and 30.07
vs 30.46). On test, persistence won that comparison (25.52 vs 28.53 and
28.15 vs 31.10). Neither station lost any 15-minute targets to the test
zero filter. At 401129 the day-type error rose by 5.46 while persistence
barely changed. At 401957 persistence improved by 2.31 and the day-type
error increased by 1.03. The reversal is period-specific. Holiday traffic
is a plausible influence, but these comparisons cannot establish the cause.
At both stations the day-type mean again beat persistence at 30 and 60
minutes. The learned models beat both methods there at every horizon.

**404453** had the highest model MAE at each horizon. It also had the
most training zeros. Across all stations, errors on zero targets increased
from 38.09 to 91.66 between 15 and 60 minutes, compared with 16.90 to
20.51 for positive targets. Zero causes are unknown. Weekday MAE exceeded
weekend MAE at all three horizons. Mean signed error (prediction minus
actual) was +0.69, +1.09 and +1.13. The 95th percentile absolute errors
were 50.79, 55.60 and 62.47. Average improvements can hide large misses.

## Long-zero sensitivity

Same predictions, excluding 1,206 targets per horizon belonging to runs
of at least 12 consecutive zeros. No thresholds, choices or fits changed.

| Ahead | Retained | Model | Persistence | All-days mean | Day-type mean |
|---|---:|---:|---:|---:|---:|
| 15 min | 191,138 | 16.99 / 25.83 | 23.23 / 34.12 | 41.14 / 60.07 | 34.22 / 51.56 |
| 30 min | 191,072 | 18.57 / 28.36 | 27.51 / 40.53 | 41.16 / 60.09 | 34.23 / 51.58 |
| 60 min | 190,940 | 20.65 / 31.45 | 37.26 / 53.67 | 41.19 / 60.12 | 34.25 / 51.60 |

Each horizon starts with 193,380 possible station origins. Require
in-partition targets, complete recent history and both training means.
Earlier history can cross the start boundary. Missing counts remain null.
Pacific timestamps are assumed and the repeated autumn hour is unresolved.
Thanksgiving and Christmas occur only in test.

## Audit and reuse

[Evaluation](../../artifacts/forecast_flow/evaluation_test.json) contains
pooled and station metrics. [Error analysis](../../artifacts/forecast_flow/test_analysis.json)
includes exclusions and both scoring views. Read these files for review.
The original runs used `python -m ml.forecast_flow.train` before freezing
and `python -m ml.forecast_flow.final` once afterwards. Both use external
`TT_DATA_DIR`. The test command refuses a repeat. Keep locally trained
pickles under `forecast_flow/tt042` outside Git and load only trusted
files matching selection hashes. Scikit-learn 1.9.1 (BSD-3-Clause) is
already pinned. The data licence limits use to noncommercial work.
