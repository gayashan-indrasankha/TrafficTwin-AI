# RQ6 travel-time protocol and TT-062 validation

Owner: Pasindu. Reviewer: Lasal (**review pending**). Protocol version: 1, drafted
25 December 2026. Workspace: `porto` only. This protocol is subject to Lasal's
review before the TT-062 Jira issue can be Done.

## Question and supported request

Can a taxi trip's duration in seconds be estimated from its origin cell,
**user-supplied destination cell**, and UTC departure time, before the trip
starts? The prediction contract is `contracts/TravelTimePrediction.schema.json`.
The historical destination cell is derived from the last GPS point of a
completed trip. This is valid as a model input only when a destination is
supplied by the user at prediction time. The contract does not include call
type or taxi stand, so neither is a baseline input. A request without a
destination is outside the supported domain.

## Data and split

Source: UCI Porto taxi trajectories, CC BY 4.0, July–August 2013 bounded
subset, cleaned in TT-061. The external file is
`TT_DATA_DIR/porto/porto_2013_07_08_features_v2.csv`. Its observed SHA-256 is
`5c560395b65a881b50b9401c0e919a8731fabd9fa8eea62802e2db4c901c610c`.
The source manifest is `data/manifests/porto_clean_features_v2.json` from
merged TT-016. The split manifest is
`data/manifests/porto_rq6_split.json`.

The split is deterministic, with no sampling or random seed. Departure is
parsed in UTC. Train departs from 1 July through 13 August, validation from
14 through 22 August, and test from 23 through 31 August. All boundaries are
midnight UTC, and each interval is left-closed, right-open. Trips whose
inferred arrival crosses a partition's end are excluded. Both records with
the one conflicting duplicate trip ID are excluded, preventing the same trip
ID from entering two partitions. Each trip contributes one row; there are no
overlapping windows. No lag or rolling target features are used. The only
temporal purge is exclusion of boundary-crossing trips. Taxi IDs are not in
the derived CSV, so same-taxi trips cannot be grouped. This is a limitation.

| Partition or exclusion | Observed rows |
|---|---:|
| Input | 239,615 |
| Train | 176,175 |
| Validation | 31,742 |
| Test, reserved and unscored | 31,621 |
| Excluded: conflicting duplicate trip ID | 2 |
| Excluded: crosses partition boundary | 75 |

Training EDA uses training targets only. Baselines are fitted on train only
and scored on the same complete validation rows. The test partition remains
unscored until TT-064, after model and protocol decisions are frozen.

## EDA (observed train trips only)

| Quantity | p50 | p90 | p99 | Maximum |
|---|---:|---:|---:|---:|
| Duration (s) | 585 | 1,140 | 2,505 | 53,550 |
| Realised GPS path distance (km) | 3.871 | 11.107 | 22.568 | 399.699 |

| UTC departure bucket | Observed trips | Median duration (s) |
|---|---:|---:|
| 00–05 | 29,685 | 540 |
| 06–11 | 51,644 | 615 |
| 12–17 | 54,034 | 615 |
| 18–23 | 40,812 | 555 |

Descriptive outlier flags, **not exclusions**: 750 observed train trips last
over 3,600 s; 862 observed train trips have realised GPS path distance over
30 km. These thresholds are for review, not tuned to validation. The long
tails could reflect genuine long trips or remaining GPS errors. There are
9,345 observed train trips whose start and destination fall in the same cell.

**Long-trip handling for TT-063:** retain every quality-approved trip in all
three partitions. Do not trim, cap or filter validation/test targets. Use the
training-only duration distribution to set any robust training treatment;
the proposed first model fits `log1p(duration_s)` on training rows, converts
predictions back with `expm1`, and reports errors in seconds on the unchanged
validation rows. Compare it with an untransformed model using validation only.
Lasal's agreement on this policy is pending; the test set remains untouched.

## Baselines and leakage rules

1. **Mean by UTC hour:** compute the training mean duration for each departure
   hour. If validation has an unseen hour, use the global training mean.
   All hours were seen in this run. Global training mean: 688.062 s.
2. **Start distance / median speed:** use the Haversine straight-line distance
   between the centres of the supplied origin and destination cells. Cells
   are 0.01-degree grid cells. Divide by the median *cell-distance speed*
   calculated on positive-distance training trips only. Fitted median:
   17.818 km/h from 166,830 observed training trips. This is a reproducible
   baseline based on distance available at request time. The realised GPS
   path distance and recorded mean speed are **never predictors**. Same-cell
   requests get 0 s from this simple baseline; 1,624 observed validation
   trips have this limitation.
3. **Mean by start-distance range:** use the same cell-centre distance available
   at trip start, grouped into fixed `<2 km`, `2–<5 km`, and `>=5 km` ranges.
   Compute one mean duration per range from training rows only. Use the global
   training mean for any range absent from training. This adds a stronger
   comparison without using the realised GPS path distance. Observed training
   counts and fitted means are: `<2 km` 55,017 and 506.206 s, `2–<5 km`
   89,692 and 666.581 s, `>=5 km` 31,466 and 1,067.260 s. All ranges
   occur in training, so validation used no fallback in this run.

The first two required baselines were fixed before their validation scores
were seen. The third baseline was added after reviewer feedback and its
validation result must be treated as exploratory until the protocol is frozen.

Validation grouping by realised trip length is **diagnostic after prediction**;
the realised distance is not a feature. Length buckets are under 2 km, 2 to
under 5 km, and at least 5 km. Time-of-day buckets are 00–05, 06–11, 12–17,
18–23 UTC. MAE and RMSE use seconds; R2 is dimensionless. All metrics are
computed by the shared `ml/common/evaluation.py` module. No validation rows
are excluded to improve a baseline's score.

## Validation baseline table (observed reference; baseline estimates)

| Group | Observed trips | Hour MAE (s) | Hour RMSE (s) | Distance / speed MAE (s) | Distance / speed RMSE (s) | Distance-range mean MAE (s) | Distance-range mean RMSE (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overall | 31,742 | 305.771 | 643.711 | 329.324 | 746.530 | 258.882 | 617.182 |
| Realised length <2 km | 5,659 | 393.421 | 424.695 | 154.465 | 246.305 | 239.020 | 286.812 |
| Realised length 2–<5 km | 14,877 | 207.661 | 277.786 | 189.417 | 301.977 | 180.402 | 262.649 |
| Realised length >=5 km | 11,206 | 391.758 | 990.047 | 603.366 | 1,194.538 | 373.101 | 972.546 |
| Departure 00–05 UTC | 5,231 | 276.927 | 408.897 | 350.636 | 569.576 | 253.696 | 369.817 |
| Departure 06–11 UTC | 8,505 | 344.792 | 886.474 | 358.730 | 985.557 | 286.049 | 865.666 |
| Departure 12–17 UTC | 9,581 | 328.686 | 585.667 | 342.668 | 681.508 | 269.067 | 552.422 |
| Departure 18–23 UTC | 8,425 | 258.228 | 523.427 | 271.230 | 624.141 | 223.094 | 496.665 |

Overall R2 is 0.006 for mean by hour, -0.337 for cell-distance / median
speed, and 0.086 for the exploratory distance-range mean. The distance-range
mean has the lowest overall validation MAE and RMSE of these baselines. The
cell-distance / median-speed baseline has the lowest MAE below 2 km.
None of these results is a test-set claim.
Exact unrounded aggregates and all group R2 values are in
`artifacts/gps_travel_time/tt062_validation.json`. The companion
`artifacts/gps_travel_time/evaluation_tt062_validation.json` follows the shared
EvaluationArtifact contract. Its primary model ID is the mean-by-hour
baseline, while the other baselines appear in `baselines`.

## Reproduction, model work and limitations

From the repository root, with the external file present:

```powershell
.venv\Scripts\python -m ml.gps_travel_time.baselines --features "$env:TT_DATA_DIR\porto\porto_2013_07_08_features_v2.csv" --output artifacts/gps_travel_time/tt062_validation.json
```

No additional dependency or random seed was used. These fixed baselines do
not require tuning. TT-063 may compare linear regression and tree models using
only the three supported request inputs, tune on validation, and keep the
same row eligibility mask. The model and preprocessing must be frozen before
TT-064 evaluates the test set once. The split and baseline evaluation were
run locally on 25 December 2026; human verification and Lasal's protocol
review are pending.
