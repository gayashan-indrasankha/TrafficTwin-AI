# Shared ML protocol (TT-012)

Owner: Yasith. Applies to RQ1, RQ2, RQ3, RQ5 and RQ6 and their
EvaluationArtifact outputs (FR-PLT-2). This is a template and procedure, not
evidence that experiments have run. Copy the sections below into each experiment's
protocol and replace every **TO CONFIRM** before freezing its final evaluation.
The approved PRD and implementation plan take precedence over older context dates.

## 1. Question

- Experiment ID, owner, reviewer and protocol version: **TO CONFIRM**.
- State the question, prediction-time inputs, target with units, intended use,
  supported domain and criteria for success relative to the required baselines.
- Record the freeze commit/date before final testing. Report a baseline win or
  unmet criterion without changing the criterion after seeing test results.

## 2. Data

- Dataset ID, manifest path, source, licence/permission, version/checksum,
  geography, period, UTC timestamps, cadence, quality rules: **TO CONFIRM**.
- Record the model manifest with source, licence, version/checksum and split.
- Choose exactly one workspace: `six-node`, `bay-area`, `team-cctv` or `porto`.
  Keep sources separate; shared geography does not establish aligned observations.
- Keep raw data outside the repository under `TT_DATA_DIR`. Publish only permitted
  small fixtures, manifests and aggregate evidence; no raw GPS, faces or plates.
- Record missingness and exclusion counts/reasons by split and group. Missing
  values stay missing, never zero-filled. Any learned imputation is fitted on
  training only and documented. Do not silently exclude difficult model rows.
- Choose exactly one artifact `label`: `observed`, `simulated`, `ml_estimate`,
  `forecast_replay` or `synthetic`. The label covers its numeric results; label
  figures/tables too. Recorded data is never called live. Tests are synthetic.

## 3. Split

- Record immutable row/group identifiers or their manifest checksums, chronological
  bounds, sample counts, timezone conversions and split algorithm: **TO CONFIRM**.
- Group dependent rows together and keep test untouched. Fit preprocessing,
  encoders, feature selection and baseline statistics on training only.
- Define temporal purge/gap and target-time boundaries. Earlier history may be
  used only when actually available at the forecast origin. Prevent targets and
  future rolling-window values from crossing a partition boundary.
- Fix and record data sampling, splitting, model and simulator random seeds,
  library versions and hardware. Do not retry seeds to improve test scores.

## 4. Leakage checks

Record checks and evidence, including failures:

- No duplicate samples or dependent scenario/clip/trip groups across splits.
- Features existed at prediction time; no target-derived or post-outcome features.
- Every fitted transform and baseline statistic used training data only.
- Tuning, early stopping and thresholds used validation only.
- Test labels remained unavailable for model selection. Freeze models, features,
  metrics, exclusion rules and baselines before evaluating test once. A bug fix
  requiring re-evaluation must be disclosed; never present it as untouched testing.

## 5. Baselines

Use the required baselines in the experiment table below. Record fitted parameters,
training scope, version and any unavailable baseline with a reason. Score each on
the same target timestamps/rows, units, horizons and groups as the candidate.
Define one explicit common eligibility mask before evaluation; report exclusions
and coverage. Do not improve a model's score by evaluating fewer hard samples.

## 6. Models

Record candidate model families, features, preprocessing pipeline, support limits,
versions/licences and fixed seeds: **TO CONFIRM**. Document why each model fits the
question and available compute. No AGPL dependencies; use RF-DETR without `[plus]`.
Trusted local model files only; never commit model binaries.

## 7. Tuning

Specify search space, budget, validation criterion, tie-breaking rule, seeds and
selected configuration: **TO CONFIRM**. Preserve validation trial results, including
weak results. Final refit policy is fixed in advance; no test-based selection.

## 8. Metrics and outputs

For aligned finite pairs, with residual `e = predicted - actual`, the shared module
computes `MAE = mean(abs(e))`, `RMSE = sqrt(mean(e**2))` and
`R2 = 1 - sum(e**2)/sum((actual - mean(actual))**2)`. RMSE uses the population
denominator. Negative R2 is retained. Singleton/constant truth makes R2 undefined:
the in-memory value is `None`; artifact records omit it and explain why in
`limitations`. No zero/one substitution or nonstandard JSON NaN/Infinity.

Evaluate each target and horizon separately; report overall scores and the required
groups. Overall scores weight samples equally, not groups equally. Use meaningful
dimension-prefixed group names such as `sensor:A` or `peak:off`. Do not average
R2 across groups. MAE/RMSE use target units; R2 uses `unit: "1"`.

`ml/common/evaluation.py` provides:

- `regression_metrics(actual, predicted)` and `per_group_metrics(..., groups)`.
- `baseline_comparison(actual, predictions, model_id=...)`: ordered table rows
  containing model ID, role and MAE/RMSE/R2. No automatic ranking hides weak results.
- `evaluate_regression(...)`: contract metric records, baselines and limitations
  for one target/horizon. It rejects empty/mismatched/nonfinite data and never
  imputes or silently drops missing pairs. Call on an explicitly filtered common mask.
- `regression_plots(...)`: labelled predicted-versus-actual with identity line and
  residual-versus-predicted PNGs. Positive residual means overprediction. Use a
  separate directory per workspace, model, split, target and horizon.
- `write_evaluation_artifact(path, artifact)`: validates against the unchanged
  `contracts/EvaluationArtifact.schema.json`, rejects nonfinite JSON numbers and
  atomically writes UTF-8 JSON. Invalid payloads leave an existing file untouched.

Illustrative integration (caller supplies real aligned arrays and metadata; no
experiment metrics are implied):

```python
from ml.common.evaluation import evaluate_regression, write_evaluation_artifact

output_path = "artifacts/forecast_speed/evaluation_speed_validation_15min.json"
scores = evaluate_regression(
    actual, {model_id: predicted, "persistence": baseline}, model_id=model_id,
    target="speed_kmh", unit="km/h", groups=sensor_groups, horizon_min=15,
)
artifact = {
    "schema_version": "1.0", "label": "forecast_replay", "experiment": "RQ2",
    "dataset_id": dataset_id, "split": split_id, "model_id": model_id,
    "environment": environment, **scores,
}
write_evaluation_artifact(output_path, artifact)
```

Save results as `artifacts/<module>/evaluation*.json`, for example
`artifacts/forecast_speed/evaluation_speed_validation_15min.json`. The backend
discovers evaluation files recursively under `artifacts/` only when their names
match `evaluation*.json`; other JSON filenames will not appear in `/evaluations`.

Supply actual version strings, seed, workspace, protocol/config/split-manifest
references and hardware in `environment` (string values). Include limitations and
coverage/exclusion evidence, either in limitations or a referenced report. The
contract has no plot/workspace fields; keep plot paths and workspace references in
the report/environment rather than adding unapproved fields. For multiple targets
or horizons, concatenate `metrics`, merge baselines by model ID and concatenate
limitations. All records in an artifact refer to its one dataset, split and model.

RQ3 may supply custom count relative-error and processing-FPS metric records to
the same writer. Define relative error explicitly (e.g. absolute count error divided
by manual count); omit undefined zero-reference ratios with a limitation. Measure
processing FPS from processed frames / elapsed wall-clock seconds; recording FPS
is separate. The writer validates shape, not the scientific validity of custom
metrics, split membership or baseline alignment; owners verify these.

## 9. Experiment requirements

| Experiment / owner | Data and split | Required comparison and analysis |
|---|---|---|
| RQ1 / Lasal | Six-node benchmark v1: hold whole demand levels, both closures and all seeds together. v2: separate in-range and high-demand tests (§9.1). | Dummy mean, per-closure constant, training-only piecewise interpolation, v2 nearest neighbour; MAE/RMSE/R2 per target and closure, seed-noise floor, matched-hardware simulation and inference runtime. |
| RQ2 / Yasith | PEMS-BAY corridor sensors; chronological 70/15/15 and standard 70/10/20, split by target timestamp. | Persistence and same time last week; direct RF/GBM per 15/30/60-minute horizon; MAE/RMSE by horizon, sensor, peak/off-peak, separate artifacts per split. |
| RQ3 / Gayashan | Permitted team clips/manual counts; split by clip or separated intervals, prevent adjacent-frame leakage. | Pretrained RF-DETR default thresholds versus validation-tuned and fine-tuned variants; held-out count MAE by direction/class, relative error and measured processing FPS. |
| RQ5 / Hesara | LargeST corridor flow. Freeze chronological boundaries before tuning. Older December collector dates do not apply. | Persistence and training time-of-day means with and without weekday/weekend grouping. Report MAE/RMSE by horizon and station with and without long zero runs (§9.2). |
| RQ6 / Pasindu | Porto bounded subset; chronological/group splits with dependent trips kept together; features known at trip start. | Training mean by hour and distance / training median speed; which distance is available at trip start is **TO CONFIRM with Pasindu** before this baseline is implemented. MAE/RMSE by trip length and time of day. No realised trip distance, duration or future GPS features as inputs. |

RQ4/calibration is not a sixth EvaluationArtifact experiment: the current enum
accepts RQ1/RQ2/RQ3/RQ5/RQ6 only. Reuse this split/leakage/baseline procedure for
FR-CAL-1, compare uncalibrated/calibrated MAE/RMSE and hourly GEH on held-out
same-site observations, and write `CalibrationResult`. Synthetic recovery must be
labelled synthetic; it is not evidence of real-world calibration.

### RQ2 — Split-scheme isolation and training EDA (TT-031)

The two RQ2 schemes overlap across roles: the interval
`2017-05-26T02:25:00Z` to `2017-06-04T03:35:00Z` (end exclusive) is validation
in 70/15/15 but test in 70/10/20. Treat the schemes as separate experiments.
Choose features, baselines, preprocessing, hyperparameters and models separately
using only each scheme's training and validation partitions. Never use 70/15/15
validation results, plots or errors to choose anything for 70/10/20, or vice
versa where a held-out role would be compromised. Freeze both experiment tracks
before inspecting either test result; a test result must not influence the other
track. Keep configurations, selection records and EvaluationArtifacts separate
and include the scheme in their split identifiers.

TT-032 baseline validation uses the fixed `ml.forecast_speed.validation.CONFIG`
independently for each track. Persistence predicts the origin reading; weekly
seasonal persistence uses the same sensor at target time minus exactly 2,016
five-minute UTC steps (no Pacific DST adjustment). Rolling-origin replay permits
earlier validation observations as history, with no values after each origin.
Targets use start-inclusive, end-exclusive validation bounds, including origins
just before validation starts. The common scoring mask requires finite truth,
complete origin features and both baseline predictions; report per-sensor
exclusions and scored-key checksums. The shared evaluator reports MAE/RMSE/R2 by
horizon and sensor. Persistence is the artifact reference, seasonal its
comparator; this representation is not trained-model performance or selection.
Save separate `evaluation_baselines_validation.json`, `coverage_validation.json`
and `validation.md` under `artifacts/forecast_speed/<scheme>/`. Keep test
evaluation and peak/off-peak error analysis for TT-034.

TT-031 EDA uses only the common training period, from `2017-01-01T08:00:00Z`
through `2017-05-08T00:05:00Z` (end exclusive). Training-only exploration may be
shared because those rows are training in both schemes. Plot daily and day-type
profiles in Pacific local time, pairwise sensor correlations on aligned UTC
readings and a weekday/hour speed heatmap. Retain missing values and show units
and the observed label. A low-speed period is not evidence of a traffic-volume
peak. The [executed EDA notebook](RQ2_EDA.ipynb),
[four figures and provenance](figures/rq2/plot_metadata.json), and
[anomaly/gap notes](RQ2_ANOMALIES.md) support the following summary.

#### Observed training-only findings

All results here are **observed**, from the common training window only:
401,291 station slots across the approved sensors, with 11 masked-zero nulls.
Clock groups use America/Los_Angeles. Means give equal weight to each available
station reading and exclude nulls without filling them. Mon–Fri includes
weekday holidays; this is a calendar grouping, not a working-day classification.

| Training descriptor | Observed result |
|---|---|
| Overall weekday mean speed | 97.30 km/h |
| Overall weekend mean speed | 102.68 km/h |
| Lowest weekday five-minute mean profile | 58.85 km/h at 07:40 Pacific; weekend mean at that same slot is 105.52 km/h |
| Lowest weekend five-minute mean profile | 97.99 km/h at 14:55 Pacific; weekday mean at that same slot is 101.45 km/h |
| Range of per-sensor daily-profile minima | 54.97 km/h (400418) to 96.08 km/h (404452); these are minima of averaged curves, not individual readings |
| Lowest cross-sensor Pearson correlation | 0.336, stations 404451 and 404452 |
| Highest cross-sensor Pearson correlation | 0.981, stations 400178 and 401567 |

The weekday profile has a pronounced morning low-speed period; the weekend
profile lacks an equivalent morning trough. The contrast changes by time of
day, so an overall day-type mean alone does not describe the daily pattern.
The sensor curves also differ materially. These observations support evaluating
the already planned calendar and historical-speed features in TT-032; they do
not select a feature set, peak-period scoring rule, baseline or model, and do
not establish that any model will beat persistence or seasonal persistence.

Correlations use aligned, pairwise-complete five-minute observations. Every
sensor pair has 36,480 paired timestamps in this training window. Common daily
cycles and temporal dependence can contribute to these correlations; they are
not causal evidence or proof of additional predictive value from nearby sensors.
Any feature/model choice must still be validated separately for each scheme.

The prepared UTC grid is complete. All masked values occur at
`2017-05-06T02:55:00Z`, one slot per sensor, matching zeros in the source.
The spring Pacific clock jump is not a missing UTC hour. Positive flat runs
and sharp changes also occur in the source: station 401957 has a longest exact
run of 155 slots, and station 400178 has an adjacent change of 94.15 km/h.
Their causes are **TO CONFIRM**. These quality descriptors are not fault
diagnoses; retain the existing zero mask without new clipping or exclusions.
See the anomaly notes for exact run bounds and the source cross-check.

#### RQ2 quality and peak-rule status before TT-034

The committed training-only decision is to **retain positive unchanged-speed
runs**, without an exclusion duration cutoff, clipping or imputation. See
[the training anomaly decisions](RQ2_ANOMALIES.md#repeated-readings-and-sharp-changes-to-review).
This decision and the existing PEMS-BAY zero-as-missing convention were carried
into TT-032/TT-033. The scoring mask additionally requires complete origin
features, finite truth and both baseline predictions. No positive flat-run
threshold was used to remove training or validation rows.

No numeric peak-hour window was fixed or used for TT-033 tuning. The
[training-only daily profiles](RQ2_EDA.ipynb) describe a weekday morning
low-speed period; they do not define peak scoring groups. TT-033 results are
overall/per-sensor validation results, not peak/off-peak comparisons.

The diagnostic definitions below were confirmed by Gayashan in chat on
**31 December 2026, after validation results and before TT-034 test evaluation**.
They were not pre-tuning numerical agreements. The shared training period was
rechecked without opening either test partition. These groups never enter the
features, model selection or primary eligibility mask.

**Peak:** Monday–Friday, **06:00 inclusive to 10:00 exclusive**, converting each
forecast **target** timestamp from UTC to `America/Los_Angeles` first (including
DST). All other hours and all Saturday/Sunday targets are **off-peak**. Weekday
holidays count as weekdays. Use the same definition for every sensor, split and
horizon. This describes low-speed hours, not measured traffic volume.

**Observed, training only:** the common training Parquet checksum is
`sha256:d38c8c7abf402483c5d734377c4cd31b4411df00c7e593047d3b1226883c98c2`.
Hourly means pool available readings across the eleven sensors; zeros already
masked as missing are not imputed. Both schemes have this same training window.

| Pacific weekday hour | Mean speed (km/h), observed |
|---|---:|
| 00 | 104.65 |
| 01 | 104.34 |
| 02 | 104.26 |
| 03 | 104.55 |
| 04 | 105.58 |
| 05 | 104.80 |
| 06 | 86.26 |
| 07 | 63.31 |
| 08 | 61.63 |
| 09 | 75.80 |
| 10 | 92.26 |
| 11 | 101.89 |
| 12 | 101.84 |
| 13 | 101.97 |
| 14 | 101.57 |
| 15 | 99.50 |
| 16 | 100.66 |
| 17 | 98.58 |
| 18 | 100.15 |
| 19 | 103.00 |
| 20 | 103.96 |
| 21 | 104.85 |
| 22 | 105.09 |
| 23 | 104.81 |

The observed weekday five-minute minimum is 58.85 km/h at 07:40. The morning
window matches the training slowdown. There is no comparable corridor-average
evening drop, but sensor 404453 averages 80.51 km/h at 17:30: the shared rule
can hide sensor-specific evening congestion. Holidays are not distinguished;
Memorial Day (29 May 2017) lies in the 70/10/20 test period. These are limitations,
not reasons to adapt the grouping after inspecting test errors.

**Near missing:** a target is near missing if its **same sensor** has at least
one missing reading in **[target − 2 hours, target + 2 hours]**, both endpoints
inclusive; every other target is **not near missing**. Missing includes PEMS-BAY
zeros masked in preparation. The radius combines the 60-minute feature lookback
and 60-minute maximum forecast horizon. This is a **retrospective diagnostic**:
future missingness can label an error group, but never influences features,
predictions, eligibility or model choice. Use available source observations at
dataset boundaries; do not invent missingness outside the recorded period.
Include earlier partition observations as context where needed. Report eligible
pair counts with every group; no strong inference is supported by a tiny group.
Missing targets and incomplete features remain excluded under the unchanged
primary mask, so the near-missing count is not the number of missing readings.

**Unchanged speeds:** retain positive flat runs. No additional duration-based
analysis or exclusions are requested. Keep all eleven sensors for primary
results and the mandatory fixed 404452 sensitivity below.

**Execution freeze:** commit and push this protocol and the synthetic-tested
evaluation runner before opening test observations. Record that freeze commit
in both independent run ledgers. Use frozen RF/GBM selections and both baselines
on identical eligible pairs, with target membership in the selected test window.
Save per-pair predictions outside Git for later analysis; record aggregate
metrics, counts and checksums. A persistent once-only guard must refuse a second
test run even after failure; any necessary bug-driven re-evaluation must be
disclosed, never presented as an untouched first evaluation.

#### RQ2 sensor 404452 pre-test handling

Fixed on 30 December 2026 from the training-only repetition audit and the
existing frozen validation records, **before TT-034 test outcomes are opened**:

- Preserve the frozen all-11-sensor primary benchmark, model parameters,
  training data, supported sensors and common eligibility masks. Do not retune
  or retrain after inspecting the sensitivity results.
- Report a mandatory secondary table excluding **only sensor 404452's scoring
  targets**, alongside the unchanged primary and per-sensor results, for both
  schemes and all horizons. Derive it from the same predictions and primary
  eligible pairs; do not create a model-specific mask. This is not training
  without that sensor: the frozen models included its training observations.
- Report 404452 separately and disclose its unusually repetitive training
  series and perfect seasonal scores in the frozen validation record. Cause is
  **TO CONFIRM**; do not claim confirmed detector failure or synthetic origin.
  Qualify real-world generalisation claims accordingly.
- Do not identify more exclusions or change parameters from TT-034 outcomes.
  Any later quality observations are descriptive limitations, not permission
  to rescore a newly selected cohort or choose new models. Report baseline
  wins and any reversal between primary and sensitivity comparisons.

See [the training audit](RQ2_ANOMALIES.md#weekly-repetition-audit--pr-40-follow-up)
and [validation sensitivity](RQ2_MODELS.md#sensor-404452-validation-sensitivity).
The peak and missingness definitions above complete the diagnostic freeze;
the sensor-handling rule remains unchanged.

This training sample covers winter and spring on one corridor. It does not
establish later-season, holiday or other-road performance. No validation/test
distribution plots, baseline scores, tuning or model performance informed this
EDA. Preserve the independent experiment tracks above, and freeze their
choices before either test result is inspected. No model has been fitted or
evaluated as part of TT-031.

### 9.1 RQ1 — Six-node simulation surrogate (TT-017, TA-24)

**Owner:** Lasal. Yasith reviewed the draft. Gayashan reviewed and approved
the final version in [PR #14](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/14).
Record the approved commit `7a92834` in the split manifest before generation.
TT-020 freezes the network and horizon after a separate pilot.

Can a surrogate predict **mean speed (km/h)** and **mean total delay (s)** on
unseen scenarios more accurately than simple baselines and faster than SUMO?
Secondary outcomes are mean journey time (s) and completion (fraction). Use only
the `six-node` workspace. These models cannot estimate OSM closures. Label SUMO
outcomes `simulated` and surrogate estimates `ml_estimate`.

#### Run accounting and targets (H1)

Use SUMO tripinfo and run counters from a single versioned configuration. Write
unfinished trips with `--tripinfo-output.write-unfinished`. Compute each trip
metric before averaging over arrivals, with one vote per arrived vehicle.

| Trip quantity | Definition | SimulationResult field |
|---|---|---|
| Entry wait | `entry_wait_s = departDelay` | `mean_entry_wait_s` |
| In-network loss | `time_loss_s = timeLoss` | `mean_time_loss_s` |
| Total delay | `total_delay_s = entry_wait_s + time_loss_s` | `mean_total_delay_s` |
| Total journey time | `total_journey_time_s = entry_wait_s + duration` | `mean_journey_time_s` |
| Speed | `3.6 × routeLength / duration` in km/h, for positive duration | `mean_speed_kmh` |

Entry wait occurs before insertion. Adding it once captures queuing outside the
network. Keep the contract name `mean_journey_time_s` for the full journey. An
illustrative trip with 12 s entry wait, 7 s loss and 100 s duration contributes
19 s delay and 112 s journey time. These are arithmetic examples.

**Completion** (`completion_rate`) is `arrived / loaded` per run, a fraction in
[0, 1]. Keep nominal demand in veh/h separate from the realised loaded count.
With zero loaded, completion is null. With vehicles loaded and none arrived,
completion is zero and trip means are null. Flag invalid durations and
inconsistent counts for investigation. Never replace missing values with zero.

Count actual arrivals (`arrival >= 0`). An unfinished trip with `arrival = -1`
contributes to no trip mean. Read running and waiting counts separately from
SUMO statistics because vehicles waiting for insertion may have no tripinfo row.
Record `unfinished = loaded - arrived` and reconcile it against running plus
waiting. Investigate removals, teleports and discrepancies before scoring. Keep
requested, loaded, departed, arrived, unfinished, teleport count, run status,
seed, runtime, network/config versions and SUMO version for audit. Always report
completion alongside arrival-only means, which can favour short trips.

For each split and target, build one mask before calling TT-012. Include
completed and partial runs with valid finite truth for that target. Exclude
failed and no-route runs from regression and retain their audit counts. Report
all exclusions and coverage by closure. Use identical rows for every model and
baseline. If a prediction is missing or nonfinite, flag the evaluation failure
instead of dropping the row for that model.

In TT-020 compare matched demand, closure and seed combinations. If completion
is flat, vary the bottleneck or run horizon in the pilot and inspect waiting,
teleports and arrival bias before freezing the configuration. If completion
remains constant, report its value and coverage and skip fitting a completion
model. Make this decision before inspecting either test set.

#### v1 — reproducible fallback

Use the frozen TT-020 network. Pair AB open and closed at each demand and seed.
Use SUMO seeds 1–10 inclusive. Keep every demand level in exactly one split.

| Split | Demand (veh/h) | Runs |
|---|---|---:|
| Train | 300, 400, 700, 800, 900, 1200, 1300, 1400 | 160 |
| Validation | 500, 1000 | 40 |
| Test | 600, 1100 | 40 |

The 240 runs represent 24 distinct scenarios. The two test demands measure
interpolation only. Report this limitation even if test scores are strong.

#### v2 — paired Latin hypercube design, subject to the 3 January gate

| Factor | Range or levels | Implementation |
|---|---|---|
| `demand_vph` | [300, 1500) veh/h | Total nominal inflow |
| `detour_speed_kmh` | [20, 50) km/h | Divide by 3.6 for AC, CD and DB in m/s |
| `heavy_vehicle_share` | [0, 0.20) | Fraction of the total inflow assigned to trucks |
| `closed_edges` | [] or ["AB"] | Pair both closure states at every point |

Use the same nominal arrival process and route policy across vehicle mixes.
Assign the truck type with probability `heavy_vehicle_share`, recording the
realised counts for audit only. Use the pilot passenger car as the reference.
Define the truck explicitly in SUMO with `vClass="truck"`, `length="12"` m,
`minGap="2.5"` m, `accel="1.0"` m/s², `decel="4.0"` m/s², `maxSpeed="13.89"`
m/s, `speedFactor="0.9"` and `speedDev="0"`. These are synthetic assumptions.
Before v2 generation, compare 0% and 20% truck pilot cases at matched seeds,
demand, speeds and closures. Inspect class speeds, insertion queues, counts and
completion. Investigate any systematic speed increase, including selection bias
from unfinished trips. Record the rationale and freeze both vehicle types before
sampling. Do not adjust parameters to force a particular effect.

Draw 120 Latin hypercube points over the first three factors. Use independent
permutations of integers 0–119, one per column in table order, using one Python
3.11 `random.Random(17)` instance. Call `rng.sample(range(120), 120)` once per
column. For each column use stratum midpoints `u = (i + 0.5) / 120` and scale
linearly to its range. Keep full precision. Cross with both closure states and
SUMO seeds 1–5, giving **1,200 planned runs**. Freeze vehicle type parameters,
routing, time horizon and network version before sampling. Use the ScenarioSpec
`factors` object for all three numeric inputs and `closed_edges` for AB. Omit
the top-level `demand_vph` when factors are supplied.

Apply the following rules in order to the zero-based demand stratum `i`. Freeze
both test partitions with all seeds and both closure states of each point
together. Verify the counts and disjoint point IDs before running SUMO.

| Partition | First matching rule | Points | Planned runs |
|---|---|---:|---:|
| High-demand test | `i >= 100` (≥ 1300 veh/h) | 20 | 200 |
| In-range test | `i % 5 == 4` | 20 | 200 |
| Validation | `i % 5 == 2` | 20 | 200 |
| Train | Remaining points | 60 | 600 |

Report the in-range and high-demand tests separately. High demand measures
extrapolation. Across its 20 design points, detour speed and truck share have
Pearson correlation ≈ 0.50. Across the 20 in-range test points, the same
factors have Pearson correlation ≈ −0.47. Both correlations limit how well
we can isolate the separate effects of detour speed and truck share.
Save point IDs, inputs, seeds, split labels, Python version, and network and
configuration checksums in the manifest. Train and score v1 and v2 separately.
Use only pre-run factors as predictors. Exclude seeds, identifiers and realised
counts. Evaluation outside the training range does not extend the supported API
domain.

#### Baselines, selection and evaluation

Fit baselines per target on eligible training rows only, in this order:

1. Global training mean.
2. Mean for the given closure state.
3. Piecewise linear interpolation of training means by demand within the
   closure state. Clamp outside the training range to the nearest endpoint.
4. For v2, nearest training point with the same closure state. Standardise
   all three numeric inputs using training-point means and population standard
   deviations fitted once on distinct eligible training points. Ignore zero-spread
   dimensions. Minimise Euclidean distance, break ties by lowest demand stratum
   and predict that point's mean across eligible training seeds.

Fit one model per target using all numeric inputs and the closure flag. Try
linear regression with demand × closure interaction, then random forests with
(trees, minimum leaf size) in order (100, 1), (100, 5), (300, 1), (300, 5), seed
17. Select model and baseline separately by lowest overall validation MAE,
breaking ties by listed order. Preserve all trials and use the selected training
fits without refitting. Freeze before scoring each test partition once.

Use TT-012 for MAE, RMSE and R² overall and by closure on the common mask. Omit
undefined R² for constant or singleton truth and explain it in limitations. Aim
for lower MAE than the selected baseline on each primary target. Report baseline
minus model MAE, including ties and losses. Inspect residuals by demand and
closure. In the caller, compare predicted and simulated changes (closed minus
open) for matching numeric inputs and seed with both outcomes eligible. Report
unmatched counts. Estimate 95% percentile intervals for MAE differences using
1,000 paired bootstrap replicates (seed 17). Resample whole demand levels (v1)
or points (v2), keeping pairs and seeds together. Flag the limited precision of
v1 with just two test levels.

Compute seed noise in the caller by split, target and full scenario (all inputs
including closure). Let `n_g` be the eligible seed count and `s_g²` the sample
variance of outcomes with denominator `n_g - 1`. For groups with at least two
eligible seeds, use `sqrt(sum(n_g * s_g²) / sum(n_g))`. Recompute run-level RMSE
on exactly those rows with equal weight per run, overall and by closure. Report
excluded groups and rows separately. Keep singleton rows in the primary scores.
Aim for RMSE close to the noise reference. Report `RMSE / noise` when noise is
positive. Seed noise is not a guaranteed lower bound. If noise is zero, report
RMSE and zero noise separately. If no groups qualify, report the comparison
unavailable. Omit undefined ratios.

Save separate TT-012 artifacts under `artifacts/surrogate/evaluation*.json`, one
per dataset, split, target and model, including distinct `v2_in_range` and
`v2_high_demand` files. Record custom summaries using the existing metric format
and record coverage and limitations as in §8. On the same hardware, time each
matched validation scenario once in SUMO and 30 times in memory after five
warm-ups. Compare median SUMO time with median warm inference time and report
their ratio. Record startup, training and API overhead separately. Check the
FR-SIM-2 warm API target of under 200 ms separately.

### 9.2 RQ5 — SR-87 northbound flow (TT-041, TA-34)

Hesara · v2 proposed 27 Dec 2026 · [Protocol approved by Yasith](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/28#issuecomment-8117881175)

How accurately can a planner forecast the count across all lanes at each
station 15, 30 and 60 minutes ahead? At the latest available five-minute
reading t, predict the single interval stamped t + 3, 6 or 12 grid steps.
Units are vehicles per five minutes throughout. This is historical replay
in `bay-area`. Use only [LargeST 2019](../../data/manifests/largest.md)
(Xu Liu et al., CC BY-NC 4.0), dataset `largest-ca-2019-v1`. Keep 2017
PEMS-BAY speed and the calibration experiment separate.

#### Cohort and chronological split

Keep all 11 TT-007 mainline stations, south to north, including low-coverage
periods. IDs are 401129, 401957, 404451, 400178, 401567, 404452, 401597,
400418, 400654, 400664 and 404453. Key observations by station and UTC
timestamp. Assign the same window to every station without shuffling.
Eight months cover multiple seasons for fitting. The next two complete
months support selection and the final two measure later-season performance.
The test window includes Thanksgiving and Christmas. Neither occurs in
validation, so validation errors may understate holiday schedule changes.
Keep both holidays in the test set under the same eligibility rules.

| Partition | Pacific dates, inclusive | UTC start, inclusive | UTC end, exclusive | Expected slots per station |
|---|---|---|---|---:|
| Train and explore | Jan–Aug 2019 | 2019-01-01 08:00 | 2019-09-01 07:00 | 69,972 |
| Validation | Sep–Oct 2019 | 2019-09-01 07:00 | 2019-11-01 07:00 | 17,568 |
| Test once | Nov–Dec 2019 | 2019-11-01 07:00 | 2020-01-01 08:00 | 17,580 |

The [manifest](../../data/manifests/largest.json) records the checksum and
bounds. Follow [TT-040](../../ingestion/sensors/README.md) for the assumed
America/Los_Angeles clock. Count elapsed time in UTC. Spring skips an hour
and both unresolved autumn hours remain missing. Preserve suspect zeros
as observed counts and report their runs separately. Never zero-fill gaps.

#### Forecast and evaluation rules

- Use only readings available through t, trailing lags and calendar features
  known at t. Fit transforms and time-of-day means on training only. Require
  both origin and target in the same partition, dropping its final 3, 6 or
  12 origins respectively. Earlier observed history may cross the start
  boundary in rolling replay. No additional embargo or future interpolation.
- Compare three baselines in this order. Persistence repeats the reading at t.
  The all-days mean pools training counts for the station and target Pacific
  five-minute clock slot. The third uses the same grouping plus the target's
  local day type (Mon–Fri or Sat–Sun, including holidays by weekday). Drop
  nulls when computing means and keep zeros. Require nonmissing
  origin, target, required history and both means. Use identical eligible rows for
  all methods per horizon. Report coverage and exclusions by reason, station,
  horizon and split. Flag unexpected prediction failures.
- Choose the strongest baseline per horizon by lowest pooled validation MAE
  on all eligible rows, then lowest RMSE, then the order above. Freeze this
  choice before testing. Publish all three scores even if persistence wins.
- After TT-032 use shared features and evaluation. In TT-042 compare direct
  random forest and gradient boosting regressors per horizon (seed 42).
  Record the feature list, search budget and versions before tuning. Select
  by lowest pooled validation MAE, then RMSE, then random forest. Keep the
  training-only fit. Record the freeze commit and date before testing once.
- Report sample-weighted MAE and RMSE overall and per station for each
  horizon, labelled `forecast_replay`. Success at a horizon means lower
  pooled test MAE on all eligible rows than the validation-selected baseline.
  Report losses too. Inspect errors
  by station, weekday and suspect-zero status. Seasonal change and possible
  detector outages limit generalisation beyond this corridor and year.

#### Sensitivity to sustained zeros

Fix the threshold at **12 consecutive five-minute zeros** from the
[training analysis](RQ5_EDA.md#missing-readings-and-zeros). On each station's
complete UTC grid, within each partition separately, flag every slot in
each qualifying run, including the first eleven. Missing or nonzero readings
break a run. Compute flags before dropping ineligible rows. This retrospective
flag uses later readings and must never enter features or training filters.

For validation and the single final test pass, report MAE, RMSE and sample
counts for every method by horizon, overall and per station. First use all
eligible rows. Then reuse the same predictions excluding only rows whose
**target** is flagged. Report removed counts and mark empty groups unavailable.
Use this second view only to assess sensitivity. Do not refit, reselect
or change the success criterion based on it.

### 9.3 RQ4 — SR-87 hourly calibration (TT-028, TA-43)

**TT-043 pre-fit rules following Hesara’s review.** Lasal owns the hooks,
Hesara owns fitting and evaluation. Follow PRD D2 using LargeST 2019
northbound mainline counts, never PEMS-BAY speeds or six-node runs.
Use the [hourly interface](../../simulation/calibration/README.md) and
[station mapping](../../simulation/calibration/stations.json) for sr87-n-v1.

Project the 11 ADR-006 station coordinates onto the ordered open SR-87 route
in a local metric plane. Require increasing positions and offsets within
50 m. Use fractional distance along each lane, one E1 loop per lane, sum
nVehContrib for [0,3600). Stations 400178 and 404452 report two lanes
versus three mapped. Review direction, lane coverage and edge positions
before fitting. Preserve separate loops when two sensors share an edge.
The OSM snapshot postdates the observations. Geometry, lane and signal
differences limit transfer.

**Fixed windows.** Use America/Los_Angeles weekdays, 07:00–09:00
and 16:00–18:00, each as two hourly bins. Fit June 3–7, 2019. Hold out
June 10–14, 2019. Use half-open UTC windows and record the local hour
filter separately. Reserve 400654 for spatial evaluation throughout.
Keep 400178 and 404452 in the ten non-reserved stations. Compare whole
station totals with all three simulated lanes without scaling or dropping
a lane. Flag the mismatch and report a separate sensitivity summary excluding
both stations using the same frozen predictions, without reselection.

**Coverage before scoring.** Use complete station-hours, each with exactly
12 distinct valid five-minute counts on the expected grid. Retain measured
zeros and flag sustained zeros under §9.2. Never impute a missing reading.
Evaluate the two weeks independently using availability masks.

1. For each weekday, divide complete bins by 10 stations × 4 hours.
   Keep days with at least 95% (38/40). Require at least four fit days
   and two temporal hold-out days.
2. For each of the ten stations, divide its complete bins on retained days
   by 4 × retained days in that week. Require at least 90% for each.
   Freeze the complete bins on those days as the common comparison set.
   Require at least one bin for each clock hour. Log all denominators,
   exclusions and failures. If a primary gate fails, report only synthetic
   recovery and the unmet gate.
3. Never use 400654 to select days or parameters. Assess it separately
   on retained hold-out days with the same 90% station gate. Report spatial
   evaluation unavailable if it fails, without changing the primary mask.

**Parameters and start state.** Base demand is 3000 veh/h. Use one multiplier
per clock hour from [0.5, 0.75, 1, 1.25, 1.5] and one shared bypass fraction
from [0, 0.025, 0.05] (0%, 2.5%, 5% cap). Keep all roads open and use the
mainline and bypass around 28379297. The former 10% setting caused teleports
at high demand. These are design choices, not observed route shares.
For each route with N vehicles, request departure i at floor(3600 × i / N)
seconds for i = 0 through N − 1. Keep the detector interval [0, 3600).

Start every hour empty with **no warm-up**, ramp demand or carry-over for
either candidates or baseline. A warm-up assumes unknown prior demand and
can preload a bypass queue. Empty starts depress downstream counts and can
bias demand multipliers upwards. Report the 404453 deficit relative to
requested demand, entry waiting, unfinished vehicles, bypass arrivals and
last-step lane queues before fitting. Zero teleports do not imply free flow.

**Eligibility.** Cache by network, schedule, demand, route share and seed.
Use all three seeds (17, 18, 19). Average simulated station counts across
them before scoring. Log every run. Disqualify the entire multiplier/share
pair with its reason if any seed fails, teleports, loads a different count
from requested or lacks a complete valid detector interval. Unfinished trips
at 3600 s are expected and allowed with valid counts. Never drop a seed,
substitute a seed or change the observed bins to rescue a candidate. If the
baseline fails or no eligible combination remains, stop and report the
failure. Compare the frozen winner and baseline on identical held-out bins.

First recover a known synthetic multiplier (e.g. 1.25) with fixed zero
bypass. Label synthetic evidence separately. Fit on eligible station-hours
excluding 400654. For each split fraction independently select the minimum
fit MAE multiplier at each hour. Select the fraction by pooled fit MAE.
Break ties by listed order. Freeze parameters, mapping and exclusions
before opening hold-out outcomes. Never derive demand from evaluation
counts. Compare against multiplier 1 and fraction 0 on identical held-out
bins. Report temporal hold-out on fit stations and the unseen station
separately. No refitting.

For simulated count M and observed count C, compute hourly
GEH = sqrt(2 (M − C)² / (M + C)), with zero for two zeros. Report mean
GEH, count MAE and RMSE over matched station-hours, plus coverage.
Use CalibrationResult with the temporal metrics, edge IDs, UTC windows
and numeric parameters. Keep the spatial breakdown in the report.
Set label/data_label to simulated/observed for real evaluation and
synthetic/synthetic for recovery. A worse calibrated score must be reported.

## 10. Error analysis

Use the same frozen test predictions to inspect required groups, residual patterns,
coverage, outliers and failures; no retuning after inspection. Record peak/closure,
occlusion/class confusion, trip-length or station-specific weaknesses as appropriate.
For runtime, state warm/cold conditions, repeats, hardware and what elapsed time
includes. Estimate uncertainty with a documented time/group-respecting procedure;
do not treat repeated seeds or overlapping windows as independent observations.

## 11. Limitations

Record missing coverage, small groups/undefined metrics, excluded data, licence
restrictions, geographic and temporal shift, unsupported inputs, negative findings,
measurement uncertainty and any unmet requirement. Link artifacts, manifests,
protocol freeze commit, configuration, figures and model card. Do not claim results,
live operation, superiority or speedup without measured evidence.

## 12. Reading confirmation

Each member must confirm in team chat that they read this template. A person may
record dated chat references below after the confirmations exist. Approval of the
task or of an earlier specification is not reading confirmation.

| Member | Confirmation / chat reference |
|---|---|
| Gayashan | Confirmed in team chat, 25 Dec 2026 |
| Lasal | Confirmed in team chat, 25 Dec 2026 |
| Yasith | Confirmed in team chat, 25 Dec 2026 |
| Hesara | Confirmed in team chat, 25 Dec 2026 |
| Pasindu | Confirmed in team chat, 25 Dec 2026 |

## Dependencies for PR review

- `jsonschema[format-nongpl]==4.25.1` (MIT): existing dev dependency also declared
  at runtime because artifact writing validates contracts outside tests.
- `matplotlib==3.10.8` (PSF-based Matplotlib licence): headless report figures,
  following the architecture's report-figure stack. No AGPL dependency added.
