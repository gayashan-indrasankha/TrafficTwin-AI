# RQ2 model card: SR-87 speed forecasting

**Yasith ? 31 December 2026 ? speed-direct-selected-v1 ? bay-area**

## Purpose and supported use

Forecast recorded sensor speed 15, 30 and 60 minutes ahead for SR-87 northbound,
San Jose. This is rolling-origin **forecast_replay**, not live traffic or a model
of the effect of closures. Source speed observations are **observed**. The
forecasts do not estimate flow, travel time or SUMO demand. Use only the eleven
supported sensors:
`401129`, `401957`, `404451`, `400178`, `401567`, `404452`, `401597`, `400418`,
`400654`, `400664`, `404453`.

## Data, licence and splits

PEMS-BAY 2017 v5 from Semin Kwak's [Zenodo release](https://zenodo.org/records/5146275),
CC BY 4.0. The source is five-minute freeway speed. Preparation converts mph to
km/h, masks zero speeds as missing, and performs no imputation or positive-flat-run
removal. All observations and timestamps remain in the bay-area workspace.
Raw series, weights and per-pair test caches are external to the repository.
See the [prepared manifest](../../data/manifests/pems-bay-corridor.json) for
source checksums and the exact derivation.

| Scheme | Train UTC [start,end) | Validation UTC [start,end) | Test UTC [start,end) |
|---|---|---|---|
| 70/15/15 | 2017-01-01 08:00 to 2017-05-08 00:05 | 2017-05-08 00:05 to 2017-06-04 03:35 | 2017-06-04 03:35 to 2017-07-01 07:00 |
| 70/10/20 | 2017-01-01 08:00 to 2017-05-08 00:05 | 2017-05-08 00:05 to 2017-05-26 02:25 | 2017-05-26 02:25 to 2017-07-01 07:00 |

The standard ratios support a split-scheme comparison, but this is an eleven-sensor
corridor subset, not the whole published PEMS-BAY benchmark. Do not compare its
scores directly with published whole-network scores as though their cohorts match.
The schemes overlap across roles and have nested test periods; they are not
independent replications. Their model selections were frozen independently from
only the corresponding validation results before either TT-034 test score was seen.

## Models and features

One direct RF and one direct histogram gradient-boosting model per horizon,
pooled across sensors, trained on training rows only. The four fixed validation
trials were RF depth 8/12 and GBM leaf-count 15/31; all other parameters and
seed 42 were fixed. Validation selected RF depth 12 as primary and GBM with
31 leaves as the family comparator at all horizons on both schemes. No
train-plus-validation refit or post-test tuning was performed. Full parameters,
weights' checksums and package versions are in the frozen manifests:

- [70/15/15 model manifest](../../artifacts/forecast_speed/70-15-15/tt033/model_manifest.json)
- [70/10/20 model manifest](../../artifacts/forecast_speed/70-10-20/tt033/model_manifest.json)

The thirteen ordered inputs are speed lags 0, 1, 2, 3, 6 and 12 five-minute
steps; previous 3-, 6- and 12-step means excluding the origin reading; and
Pacific origin-hour and weekday sine/cosine encodings. Every required speed
must be available. There is no learned imputation, scaling, sensor ID feature,
neighbour sensor feature or future observation in the feature vector.
The schema is `speed-origin-features-v1`. The seed and packages were retained
from TT-033; the API loads only trusted local weights after checksum/schema checks.

## Evaluation method and timing

Gayashan confirmed the diagnostic rules in chat on 31 December 2026 **after
validation results and before TT-034 evaluation**. Training-only verification
supported weekday 06:00-10:00 Pacific. The rules, runner and passing synthetic
tests were committed and pushed as
`1e02fe752ba0ce262ad5d0b8ce014eb2ce38f209` before both full test evaluations.
See the [protocol](ML_PROTOCOL.md#rq2-quality-and-peak-rule-status-before-tt-034)
and [training-only evidence](../../artifacts/forecast_speed/tt034_training_profile.json).
TT-035 previously exercised a single replay origin for application verification;
it did not calculate aggregate test errors or select models from future truth.

Each scheme was then evaluated once using its frozen TT-033 weights. The runner
has a persistent external reservation which also blocks retries after failure.
It saves predictions, truth, keys and group flags outside Git, plus source/model
checksums, the freeze commit and cohort counts. Later checks and this card use
those saved records; no inference was repeated. An independent sklearn audit of
cached predictions matched 408 aggregate metric rows and all twelve result
artifacts passed schema validation and backend discovery:
[verification record](../../artifacts/forecast_speed/tt034_verification.json).

Both baselines are reported: persistence y(origin), and same-sensor speed at
**target minus exactly 2016 UTC steps**. All four methods share the same eligible
pairs for each horizon: target belongs to the selected test interval, truth is
finite, origin features are complete and both baseline values are available.
Missing predictions would fail the evaluation rather than create a different
model-specific cohort. Earlier partition observations provide legitimate origin
history. Offline membership is by target; the replay API additionally requires
origins inside test, so some earliest offline targets have origins preceding
the API's allowed origin window. Conversely, late API origins can display
predictions beyond the recorded test end; those targets are not scored here.

Groups are diagnostic only: Pacific target-time Monday-Friday [06:00,10:00)
peak, otherwise off-peak; near-missing if the same sensor has missing data within
inclusive target +/-2 hours, using available recorded context at dataset edges.
Future missingness is retrospective, never an input or eligibility condition.
The fixed secondary table removes only 404452 scoring targets, with unchanged
predictions and training. MAE/RMSE are km/h; R2 is dimensionless and remains
undefined for constant/singleton truth. Every group includes N; records are
serially correlated, so N is not an independent sample size.

## Results

**Label: forecast_replay.** The following are frozen primary RF results.
Both baselines and the GBM comparator are retained in the linked tables and
artifacts, even where a baseline wins. Lower errors did not trigger new selection.

| Scheme | Horizon (min) | N pairs | RF MAE (km/h) | RF RMSE (km/h) | RF R2 | Persistence MAE (km/h) | Seasonal MAE (km/h) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 70-15-15 | 15 | 85822 | 2.0271 | 4.7831 | 0.9101 | 2.3133 | 3.8417 |
| 70-15-15 | 30 | 85822 | 2.7160 | 6.5749 | 0.8301 | 3.2888 | 3.8418 |
| 70-15-15 | 60 | 85822 | 3.3713 | 7.9070 | 0.7543 | 4.8371 | 3.8421 |
| 70-10-20 | 15 | 114488 | 2.0214 | 4.8442 | 0.9022 | 2.3171 | 3.9497 |
| 70-10-20 | 30 | 114488 | 2.7040 | 6.6152 | 0.8176 | 3.2781 | 3.9498 |
| 70-10-20 | 60 | 114488 | 3.3476 | 7.8610 | 0.7424 | 4.7280 | 3.9500 |

RF has lower overall MAE/RMSE than both baselines at all three horizons on both
schemes. GBM has slightly lower 15-minute RMSE on 70/10/20 (4.8421 versus RF's
4.8442 km/h), although its MAE is higher. The validation-selected primary remains
RF; no model is selected from this test difference.
This does not imply equal performance in all conditions: at 60 minutes,
RF peak MAE is 11.2169 versus 2.2705 off-peak on 70/15/15, and 11.1184 versus
2.2889 on 70/10/20. The overall means are dominated by off-peak pairs.

At sensor 404452 the seasonal baseline has exactly zero test MAE/RMSE at all
horizons on both schemes and beats RF. Do not hide this baseline win or claim
a confirmed detector fault. Its training series was unusually repetitive; cause
remains TO CONFIRM. Models were not retrained without it. The complete
[error analysis](RQ2_TEST_EVALUATION.md) shows both the all-sensor primary and
mandatory without-404452 sensitivity tables, per-sensor, peak/off-peak and
near/not-near-missing errors for RF, GBM and both baselines, with common counts.

Every horizon excludes the same disjoint counts of 11 missing truths, 143
incomplete-feature pairs with valid truth, and 11 missing-baseline pairs with
valid truth/features. Candidate totals differ by split; full per-sensor counts
and scored-key hashes are in the result records. The near-missing group has
only 385 eligible pairs per horizon on each scheme. Its comparatively small
errors cannot establish robustness to outages: missing truth/features were
excluded and the schemes share the same overlapping source period.

Results and six contract-valid artifacts per scheme:

- [70/15/15 complete results](../../artifacts/forecast_speed/70-15-15/tt034/test_results.json)
  and [comparison tables](../../artifacts/forecast_speed/70-15-15/tt034/test_results.md)
- [70/10/20 complete results](../../artifacts/forecast_speed/70-10-20/tt034/test_results.json)
  and [comparison tables](../../artifacts/forecast_speed/70-10-20/tt034/test_results.md)

Each directory contains `evaluation_rf_{15,30,60}min_test.json` and
`evaluation_gbm_{15,30,60}min_test.json`, discovered by the existing backend.
Frozen primary IDs are `speed-<scheme>-rf-<horizon>min-v1`; the package/model
version remains `speed-direct-selected-v1`. No model binary is committed.

## Limitations and appropriate claims

- One corridor, limited sensors and one recorded half-year, with correlated rolling-origin
  examples. No evidence of live, other-corridor or full-network performance.
- Two overlapping test periods are not independent confirmation. Only a bounded
  four-trial validation search and one random seed were used; no uncertainty
  intervals or significance claims are provided.
- Weekday holidays count as weekdays. Memorial Day, 29 May 2017, is in the
  70/10/20 test period. The shared morning peak misses 404453's evening slowdown;
  these are low-speed hours, not measured flow-volume peaks.
- Near-missing is retrospective and tiny, with one missing reading per sensor.
  It must never be used as a deployable feature or proof of missing-data resilience.
  Common-mask exclusions can omit hard cases; no imputation performance was tested.
- The source's unusually repetitive sensor 404452 limits real-world interpretation.
  Positive unchanged-speed runs were retained without a duration cutoff or
  additional post-test sensitivity analysis.
- Weekly seasonality is an exact UTC lag, not a local-clock holiday/DST-aware model.
  Models use no neighbour-sensor or event information.
- No new hyperparameters, sensor exclusions or revised diagnostic windows were
  chosen after test. These scores do not establish causal closure effects or
  promise a particular error for an individual forecast.

## Reproduction and review

Use the documented [once-only runner and saved-cache workflow](../../ml/forecast_speed/README.md#tt-034-frozen-once-only-test-evaluation).
Do not delete completed guards or rerun the test to choose better results.
The pre-test full Python suite passed with 564 tests and 21 optional CV/SUMO
skips; source checks and metric/artifact verification are described above.
Raw data and weights remain external. Reviewer approval and Yasith's personal
walkthrough are not invented by this card; see `docs/AI_USE.md` for the recorded
automated work and any outstanding human verification.
