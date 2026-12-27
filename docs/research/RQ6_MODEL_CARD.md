# RQ6 Porto travel-time model card (TT-064)

Owner: Pasindu. Final evaluation: 27 December 2026. Workspace: `porto`.
The selected model is `porto_travel_time_hgb_log_200_31`, version
`tt063-v1-04db03912833`. It was selected by overall validation MAE before
test evaluation, with no refit or change to its binary afterwards. Its frozen
SHA-256 is `04db0391283373ad026ea743e1ff789e40bce29b88b0d6795726a08bfa412af1`.
The external binary is `TT_DATA_DIR/porto/models/tt063_model.pkl`; it is not
distributed in this repository. The one-time test run is recorded in
`artifacts/gps_travel_time/tt064_test_run.json`. Exact unrounded results are in
`artifacts/gps_travel_time/evaluation_tt064_test.json`.

## Intended use and inputs

Estimate travel time in seconds for a Porto taxi trip when **origin cell,
user-supplied destination cell, and UTC departure time** are known before
departure. The model uses the two cell centres, their straight-line distance,
and cyclic UTC hour/weekday features. The historical destination cell comes
from the completed trip's last GPS point; production use requires the user to
supply a destination before prediction. It does not accept call type or taxi
stand. Realised distance, duration, and subsequent GPS points are not inputs.
It is an offline `ml_estimate`, not a live traffic observation.

Training data: observed UCI Porto taxi trajectories (CC BY 4.0), bounded to
July-August 2013. The cleaned feature CSV checksum is
`5c560395b65a881b50b9401c0e919a8731fabd9fa8eea62802e2db4c901c610c`.
The chronological split contains 176,175 train, 31,742 validation, and
31,621 held-out test trips. Full trip IDs with conflicting duplicates and
boundary-crossing trips were excluded by the frozen TT-062 rule. The
histogram gradient-boosted regressor was fitted only on train using
`log1p(duration_s)`, seed 42, then selected on validation. Its outputs are
converted back to seconds and floored at zero. The frozen split and model
details are in `docs/research/RQ6_PROTOCOL.md` and the TT-063 manifest.

## One-time held-out test result

Counts are **observed** trips. Error statistics compare each `ml_estimate`
with its observed duration. MAE and RMSE are seconds; R² is dimensionless.
All five methods were evaluated on the same complete test trips. Baselines
were fitted on train only. Results are rounded to three decimals here.

| Method | MAE (s) | RMSE (s) | R² |
|---|---:|---:|---:|
| Selected model | **210.112** | **508.707** | **0.190** |
| Mean by UTC hour | 307.922 | 563.834 | 0.004 |
| Cell distance / training median speed | 332.381 | 712.965 | -0.592 |
| Mean by start-distance range | 262.776 | 533.985 | 0.107 |
| Median by start-distance range | 239.880 | 541.372 | 0.082 |

The selected model has lower overall MAE and RMSE than every frozen baseline
on this test split. These results do not establish performance in other
cities, periods, transport modes, or live traffic conditions.

### Error by realised trip length

Realised GPS path length is used **after prediction** only to diagnose errors.
It is never supplied to the model or baselines. The distance-range baselines
use cell-centre distance available at trip start, which is a different field.

| Realised length | Observed trips | Model MAE (s) | Model RMSE (s) | Model R² | Median-range MAE (s) |
|---|---:|---:|---:|---:|---:|
| <2 km | 5,679 | 143.098 | 245.898 | -0.106 | 155.211 |
| 2-<5 km | 14,749 | 138.883 | 252.412 | -0.005 | 161.783 |
| >=5 km | 11,193 | 337.970 | 785.141 | -0.066 | 385.748 |

**Why R² is negative for short and long trips:** R² compares squared error
within each group with always predicting that same test group's observed mean
duration. Negative R² means the model's squared error exceeds that reference
within the group; that reference is an explanatory benchmark, not a deployable
baseline because it uses test outcomes. For trips under 2 km, the model's
245.898 s RMSE is large relative to the variation of observed durations in
that restricted group, giving R² -0.106. For trips of at least 5 km, the
785.141 s RMSE is high, giving R² -0.066. Longer and unusually slow trips
have large squared-error influence. Missing road-network route and traffic
conditions, along with GPS-derived duration and distance error, are plausible
contributors; this evaluation does not isolate their causal effects. The
middle group is also slightly negative (-0.005). All negative values are
reported as measured; they were not clipped or used to revise the model.

### Error by UTC departure time

| Departure UTC | Observed trips | Model MAE (s) | Model RMSE (s) | Model R² |
|---|---:|---:|---:|---:|
| 00-05 | 5,857 | 181.533 | 375.314 | 0.306 |
| 06-11 | 8,198 | 228.976 | 619.996 | 0.125 |
| 12-17 | 9,712 | 235.010 | 570.492 | 0.152 |
| 18-23 | 7,854 | 180.945 | 364.904 | 0.312 |

## Limits and reproduction

The taxi ID is unavailable, so trips by the same vehicle cannot be grouped
across partitions. Duration is inferred from 15-second GPS sampling. The
bounded subset and its heuristic cleaning can retain GPS errors; no long
trips were removed from validation or test. The training coordinate bounds
are broad and should not alone determine production support. The model has
no road-network route, congestion feed, or destination inference. It must
only be loaded from the trusted external file after checksum verification;
untrusted uploaded pickle files are not supported.

The evaluator in `ml/gps_travel_time/test_evaluate.py` checks source and model
checksums, the selected model ID, features, and frozen split counts before
scoring. It creates a run marker before prediction and refuses a second test
run. The model manifest's `test_scored: false` records the **pre-evaluation**
TT-063 state; this card and the TT-064 artifact record the final test result.
No raw trajectories, per-trip predictions, or model binary are committed.
