# RQ2 — TT-032 validation baselines

Label: `forecast_replay`. Recorded PEMS-BAY SR-87 northbound speeds, not live
data. MAE/RMSE are in km/h; sample counts are sensor-target pairs. No trained
model, model selection or test-performance evaluation is reported here.

The source is Semin Kwak's PEMS-BAY CSV v5, CC BY 4.0, as documented in
[the prepared dataset manifest](../../data/manifests/pems-bay-corridor.json).
Zero speeds were already masked as missing by TT-030; nothing is imputed here.
Input file checksums and the exact runtime/configuration are recorded separately
for each scheme. Raw observations stay outside the repository.

## Independent experiment tracks

Features, baselines and scoring masks were fixed in
`ml.forecast_speed.validation.CONFIG` and the RQ2 protocol before either scoring
run. The 70/10/20 run was executed first, then 70/15/15, without changing this
configuration. Neither track uses the other track's results for selection.
The validation periods overlap the other scheme's held-out roles; these results
must not guide feature, hyperparameter or model choices for the other track.
Both tracks still require independent model development in TT-033.

| Scheme | Validation target start (inclusive, UTC) | Validation target end (exclusive, UTC) |
|---|---|---|
| 70/10/20 | 2017-05-08T00:05:00Z | 2017-05-26T02:25:00Z |
| 70/15/15 | 2017-05-08T00:05:00Z | 2017-06-04T03:35:00Z |

The runner opens only its own training and validation files, using up to a week
of preceding training history. It does not open a test partition. Replay is
rolling-origin: earlier validation observations can be known history at later
origins, but each prediction uses only readings available at that origin.
Partition membership uses target timestamps, so the first validation targets
have origins just before the validation boundary. There is no boundary gap
introduced by dropping the first horizon-length part of validation.

## Scoring and results

Persistence predicts the origin reading. Seasonal persistence predicts the same
station's reading exactly one week before the target: `y(t+h-2016)`. The weekly
offset uses UTC steps; it does not adjust for Pacific local daylight saving.
Neither baseline fits parameters. No random sampling or seed-dependent step is
used. The shared evaluator computes MAE/RMSE/R2 overall and per sensor.

For each horizon, both baselines use one common mask requiring a finite
validation target, complete origin features and both finite baseline predictions.
The feature requirement makes these baseline comparisons compatible with the
current feature pipeline, but these are not scores on every raw validation row.
Any later change in model coverage must be disclosed and compared on a common
mask again. Coverage files include per-sensor scored-key hashes to check this.

| Scheme | Horizon (min) | Scored pairs | Persistence MAE | Persistence RMSE | Seasonal MAE | Seasonal RMSE |
|---|---:|---:|---:|---:|---:|---:|
| 70/10/20 | 15 | 57,276 | 2.527605 | 6.177523 | 3.187803 | 8.838928 |
| 70/10/20 | 30 | 57,276 | 3.798989 | 9.780066 | 3.187898 | 8.838965 |
| 70/10/20 | 60 | 57,276 | 5.868233 | 14.699992 | 3.187991 | 8.839005 |
| 70/15/15 | 15 | 85,942 | 2.461194 | 6.127196 | 3.549783 | 9.969982 |
| 70/15/15 | 30 | 85,942 | 3.614608 | 9.467540 | 3.549847 | 9.970004 |
| 70/15/15 | 60 | 85,942 | 5.378975 | 13.700755 | 3.549909 | 9.970027 |

Persistence has lower aggregate MAE/RMSE at the shortest horizon in each track;
seasonal persistence has lower aggregate MAE/RMSE at the longer horizons.
These comparisons do not select a trained model or establish a test result.
Seasonal scores vary slightly across horizons because missing feature histories
can exclude different target timestamps even when total sample counts match.

Full tables contain both baselines, all horizons, overall and every corridor
sensor, with R2 and scored counts:

- [70/10/20 full validation table](../../artifacts/forecast_speed/70-10-20/validation.md)
- [70/15/15 full validation table](../../artifacts/forecast_speed/70-15-15/validation.md)

All 11 selected sensors have scored pairs at every horizon. Exclusions below
are disjoint and have the same totals at each horizon within a scheme:

| Scheme | Candidate pairs per horizon | Missing target | Invalid features with valid target | Missing baseline with valid target/features | Scored pairs |
|---|---:|---:|---:|---:|---:|
| 70/10/20 | 57,332 | 3 | 39 | 14 | 57,276 |
| 70/15/15 | 85,998 | 3 | 39 | 14 | 85,942 |

Per-sensor reasons and provenance are in the
[70/10/20 coverage report](../../artifacts/forecast_speed/70-10-20/coverage_validation.json)
and [70/15/15 coverage report](../../artifacts/forecast_speed/70-15-15/coverage_validation.json).
The [70/10/20 EvaluationArtifact](../../artifacts/forecast_speed/70-10-20/evaluation_baselines_validation.json)
and [70/15/15 EvaluationArtifact](../../artifacts/forecast_speed/70-15-15/evaluation_baselines_validation.json)
validate against the existing contract. Persistence is the primary reference
and seasonal its comparator to fit that contract; no learned model is implied.

## Reproduction and checks

Set `TT_DATA_DIR` to the external prepared dataset folder, then run from the
repository root:

```powershell
.venv\Scripts\python -m ml.forecast_speed.validation 70-10-20
.venv\Scripts\python -m ml.forecast_speed.validation 70-15-15
```

Each command prints the labelled overall score rows shown above and writes its
own aggregate files. No raw pairs or per-row predictions are written to Git.

Checks run on 27 December 2026:

```text
.venv\Scripts\python -m ruff check .
All checks passed!

.venv\Scripts\python -m pytest -q tests/test_speed_validation.py tests/test_speed_baselines.py tests/test_speed_features.py tests/test_speed_horizons.py
45 passed in 8.24s

.venv\Scripts\python -m pytest
314 passed, 1 skipped in 18.05s
```

The skipped test requires SUMO, which is not installed. Focused tests include
hand-computed scores, missing-history common masks, disjoint exclusions, boundary
targets and guarded file reads that reject test/other-scheme access. Earlier
feature and baseline tests cover future-value leakage and sensor isolation.
Independent real-data read-back checks matched all table MAE/RMSE values against
NumPy calculations, all mask hashes and exclusion sums against source histories,
and both schema-valid artifacts against the tables and input checksums.

## Completion evidence and remaining work

- Feature code with leakage tests: `features.py`, `baselines.py` and the focused
  feature/horizon/baseline tests pass. Stateless transforms use no learned
  preprocessing; past windows and exact target-time boundaries are tested.
- Validation table for all required horizons and at least five sensors: both
  linked tables cover all three horizons and all 11 sensors for both baselines.

TT-032's local implementation criteria are met. Human review and merge remain
pending. No trained-model or test evaluation was run. Peak/off-peak
error analysis and final model test evaluation remain for TT-034. Human
verification of AI assistance remains TO CONFIRM in `docs/AI_USE.md`.
