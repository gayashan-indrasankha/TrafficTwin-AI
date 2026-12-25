# TT-063 RQ6 travel-time model validation

Owner: Pasindu. Dataset/workspace: observed bounded UCI Porto taxi subset,
`porto` only. Protocol: `docs/research/RQ6_PROTOCOL.md` version 2, fixed in
commit `53d735a` before any TT-063 model fit. The test partition was not scored.

## Method

The input is the external TT-016 v2 feature CSV with SHA-256
`5c560395b65a881b50b9401c0e919a8731fabd9fa8eea62802e2db4c901c610c`.
The TT-062 chronological split supplies 176,175 observed train and 31,742
observed validation trips. Both conflicting duplicate-ID rows and all 75
boundary-crossing trips remain excluded by the documented split rule. Every
candidate and baseline uses exactly those validation rows. No validation or
test target is used to fit features or models.

The nine numeric features derive only from origin cell, user-supplied
destination cell, and UTC departure timestamp: both cell centres, their
straight-line distance, UTC hour sine/cosine, and UTC weekday sine/cosine.
Recorded trip duration and GPS path distance are never predictors. The
selected model fits `log1p(duration_s)` on training rows; predictions are
converted to seconds and floored at zero. No long trip is removed or capped.
Candidate selection uses lowest overall validation MAE in seconds, then RMSE,
then the fixed candidate order. Seed 42 is fixed for the tree candidates.

## All validation trials (ML estimates versus observed reference)

| Candidate | Overall MAE (s) | Overall RMSE (s) | Selected |
|---|---:|---:|---|
| Linear regression, raw target | 246.349 | 603.897 | No |
| Linear regression, log1p target | 441.477 | 26,115.426 | No |
| Histogram gradient boosting, log1p, 100 iterations / 15 leaves | 210.157 | 602.083 | No |
| Histogram gradient boosting, log1p, 200 iterations / 31 leaves | **206.952** | **598.605** | Yes |

The log-target linear candidate performed poorly, particularly on RMSE; its
result is retained without tuning it away. The selected model's overall R2
is 0.141. These are validation results used for selection, not independent
test results. The fixed candidate run was repeated once after adding model
checksum verification and feature-schema metadata; no hyperparameters or
selection rules changed and the reported scores were identical.

## Selected model against every baseline (ML estimates versus observed reference)

| Method | Overall MAE (s) | Overall RMSE (s) | Overall R2 |
|---|---:|---:|---:|
| Selected histogram gradient boosting | **206.952** | **598.605** | 0.141 |
| Mean by UTC hour | 305.771 | 643.711 | 0.006 |
| Cell distance / training median speed | 329.324 | 746.530 | -0.337 |
| Training mean by start-distance range | 258.882 | 617.182 | 0.086 |
| Training median by start-distance range | 237.131 | 624.091 | 0.066 |

The selected model has lower validation MAE and RMSE than both distance-range
baselines. This is not a test-set claim.

## Required validation groups (ML estimates versus observed reference)

The count column is **observed**. The score columns are **ml_estimate** errors
against those observed durations. Realised trip length is used only to group
errors after prediction.

| Group | Observed trips | Model MAE (s) | Model RMSE (s) | Median-range MAE (s) | Median-range RMSE (s) |
|---|---:|---:|---:|---:|---:|
| Realised length <2 km | 5,659 | 136.839 | 207.350 | 145.979 | 216.052 |
| Realised length 2–<5 km | 14,877 | 140.162 | 240.349 | 163.036 | 260.622 |
| Realised length >=5 km | 11,206 | 331.029 | 957.389 | 381.531 | 994.745 |
| Departure 00–05 UTC | 5,231 | 176.307 | 338.164 | 209.630 | 356.816 |
| Departure 06–11 UTC | 8,505 | 234.169 | 850.265 | 259.811 | 872.695 |
| Departure 12–17 UTC | 9,581 | 229.048 | 529.966 | 264.253 | 570.440 |
| Departure 18–23 UTC | 8,425 | 173.376 | 479.393 | 200.468 | 499.511 |

The long distance group's error is higher. Remaining GPS error, unusually
long taxi trips, and missing road-network travel distance limit these results.
The training maximum duration is 53,550 s; long validation and test trips
were not excluded. TT-064 will evaluate the frozen model on the test set once.

## Saved artifacts and reproduction

- `artifacts/gps_travel_time/tt063_trials.json`: all frozen candidates and
  baseline overall scores.
- `artifacts/gps_travel_time/evaluation_tt063_validation.json`: contract-valid
  EvaluationArtifact with model and four baseline scores by group.
- `artifacts/gps_travel_time/tt063_model_manifest.json`: model version, SHA-256,
  feature schema, dataset and split references, fitted scope, software versions,
  and observed training bounds.
- The selected pickle binary is outside Git at
  `TT_DATA_DIR/porto/models/tt063_model.pkl` (715,441 bytes observed). Its
  SHA-256 is
  `04db0391283373ad026ea743e1ff789e40bce29b88b0d6795726a08bfa412af1`.
  Load it only from a trusted local source after checking that checksum.

Reproduce from the repository root with `TT_DATA_DIR` set to the external
data directory:

```powershell
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m ml.gps_travel_time.train --features "$env:TT_DATA_DIR\porto\porto_2013_07_08_features_v2.csv" --model "$env:TT_DATA_DIR\porto\models\tt063_model.pkl"
```

The local run used Python 3.11.9, NumPy 2.4.6 and scikit-learn 1.9.1 on an
Intel64 Family 6 Model 140 processor. [scikit-learn 1.9.1](https://pypi.org/project/scikit-learn/1.9.1/)
is pinned under the BSD-3-Clause licence for linear regression and histogram
gradient boosting. [NumPy 2.4.6](https://pypi.org/project/numpy/2.4.6/) is also
pinned because the trainer imports it directly for feature matrices, target
transforms and prediction checks. PyPI lists its licence expression as
BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0. The dataset licence is
CC BY 4.0. Model and data binaries stay outside the repository. Gayashan's
PR #24 review confirmed the pretraining selection rule, leakage checks, and
table values against the result files; final approval remains pending the
requested tests and dependency pin.
