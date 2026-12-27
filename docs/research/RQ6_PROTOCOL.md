# RQ6 travel-time protocol and TT-062 validation

Owner: Pasindu. TT-062 protocol reviewer: Gayashan (review reported by the
team after PR #21 merged). Protocol version: 2, updated 25 December 2026
before TT-063 model training. Workspace: `porto` only.

TT-064 scored the frozen model on the test split once on 27 December 2026; see [the final RQ6 model card](RQ6_MODEL_CARD.md). Earlier references to an unscored test set describe the pre-TT-064 protocol state.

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
The team will review this model treatment in TT-063; the test set remains untouched.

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
4. **Median by start-distance range:** use the same fixed start-distance ranges
   (`<2 km`, `2–<5 km`, `>=5 km`) and compute one median duration per range
   from training rows only. Use the global training median for any range absent
   from training. Score it on exactly the same validation trips as every model
   and the other baselines. The training medians are 375 s, 600 s, and 930 s
   in ascending distance-range order; the global fallback is 585 s. This
   baseline was defined before TT-063 training.

The first two required baselines were fixed before their validation scores
were seen. The distance-range mean was added after reviewer feedback; its
validation result is exploratory. The distance-range median is specified here
before its validation result or any TT-063 model fit is seen.

## TT-063 model-selection rule (fixed before model training)

Selection rule frozen in commit `53d735a` before model training: select the
candidate with the **lowest overall validation MAE in seconds** on
the identical TT-062 eligible rows. Always report overall and grouped RMSE
alongside MAE, and report R2. Break an exact MAE tie by lower overall
validation RMSE, then by the candidate order below. Preserve every trial,
including any result worse than a baseline. Compare the selected model with
both start-distance-range baselines and the two original RQ6 baselines.

The candidate budget is fixed: ordinary linear regression on raw duration,
linear regression on `log1p(duration_s)`, and histogram gradient boosting on
`log1p(duration_s)` at two fixed configurations: 100 iterations with 15
leaves, and 200 iterations with 31 leaves, both at learning rate 0.05.
Candidate order is the order in this sentence. Use random seed 42 for the
tree models. Every candidate trains on the training partition only. Convert
log-target predictions with `expm1` and clamp any negative predictions to
zero seconds, including raw linear predictions. No validation or test target
is used for feature fitting. The selected model will remain trained on train
only for TT-064; there is no train-plus-validation refit before the one-time
test evaluation.

Features come only from the supported request: origin/destination cell-centre
longitude and latitude, their straight-line distance in km, sine/cosine of
UTC departure hour, and sine/cosine of UTC weekday. No call type, taxi stand,
realised GPS path, elapsed duration, arrival point or future positions are
model inputs. Missing or malformed inputs are rejected, not imputed.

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

| Group | Observed trips | Distance-range median MAE (s) | Distance-range median RMSE (s) |
|---|---:|---:|---:|
| Overall | 31,742 | 237.131 | 624.091 |
| Realised length <2 km | 5,659 | 145.979 | 216.052 |
| Realised length 2–<5 km | 14,877 | 163.036 | 260.622 |
| Realised length >=5 km | 11,206 | 381.531 | 994.745 |
| Departure 00–05 UTC | 5,231 | 209.630 | 356.816 |
| Departure 06–11 UTC | 8,505 | 259.811 | 872.695 |
| Departure 12–17 UTC | 9,581 | 264.253 | 570.440 |
| Departure 18–23 UTC | 8,425 | 200.468 | 499.511 |

Overall R2 is 0.006 for mean by hour, -0.337 for cell-distance / median
speed, 0.086 for the distance-range mean, and 0.066 for the distance-range
median. The distance-range median has the lowest overall validation MAE; the
distance-range mean has the lowest overall RMSE. The median also has the
lowest MAE below 2 km.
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

The TT-062 baselines used no additional dependency or random seed. TT-063
uses pinned scikit-learn 1.9.1 and seed 42 for its tree candidates. The model
and preprocessing must be frozen before TT-064 evaluates the test set once.
The TT-063 validation results and model artifacts are documented in
`docs/research/RQ6_TT063_VALIDATION.md`. The split and baseline evaluation
were run locally on 25 December 2026; Gayashan reviewed the TT-062 protocol
in place of Lasal, as reported in the team message.
