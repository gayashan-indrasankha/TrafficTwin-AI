# PEMS-BAY preparation (TT-030)

Install the repository's pinned dependencies with `python -m pip install -e ".[dev]"`.
Set the environment variable `TT_DATA_DIR` to an external directory containing
`PEMS-BAY.csv`, then run from the repository root:

```powershell
$env:TT_DATA_DIR = 'C:\path\to\TrafficTwin-data'
.venv\Scripts\python -m ml.forecast_speed.prepare
```

The CLI verifies the existing source manifest checksum and extracts the accepted
TT-007 SR-87 northbound stations through TT-040's reader. It converts mph to km/h,
checks the five-minute UTC grid, sorts records, collapses identical duplicates,
rejects conflicting duplicates/off-grid times, and preserves gaps as nulls.

The separate modelling copy masks PEMS-BAY zero speeds as null with `quality_flag`
`missing`. Negative/nonfinite/blank readings also stay missing. No imputation is
performed. Existing raw files and `sensors/` observations, including their original
suspect flags, are untouched. This rule does not apply to LargeST flow.

Outputs under `TT_DATA_DIR/forecast_speed/` (outside Git):

- `pems-bay-corridor-step1.parquet`: Observation-shaped speed rows, UTC timestamps,
  km/h units, the source dataset version and `observed` label.
- `pems-bay-corridor-step1.missingness.json`: labelled per-sensor expected, valid,
  source-missing, zero-as-missing and total-missing slot counts and fractions;
  duplicate/time audit and source checksum.

Missingness uses the full source UTC grid as its denominator. A missing speed
retains its row and timestamp. Counts are missing source slots, not forecast-target
exclusions, which depend on horizons and eligibility rules in later tasks.
The [existing source manifest](../../data/manifests/pems-bay.json) records the
source, licence, checksum and unsplit source status.

## Step 2: chronological partitions

After step 1, with the same environment variable set:

```powershell
.venv\Scripts\python -m ml.forecast_speed.splits
```

Both `70-15-15` and `70-10-20` use the complete UTC timestamp grid, including
missing readings. Training and test counts use Python `round(N * ratio)`;
validation receives the remainder. All sensors share the same boundaries.
Intervals include the start and exclude the end. There is no shuffling, fitting
or imputation. Invalid/incomplete grids and unmasked zero speeds are rejected.

Files are written outside Git under `TT_DATA_DIR/forecast_speed/`:

- `splits/<scheme>/train.parquet`, `validation.parquet` and `test.parquet` keep
  the existing Observation schema and preserve every input row, including nulls.
- `pems-bay-corridor-splits.json` records exact UTC boundaries, slot/row/missing
  counts, rounding policy and the step-1 input checksum. It is a split audit,
  separate from the prepared-data manifest recorded in step 3.

Future forecast examples must use these boundaries for their **target** timestamps:
training labels never cross into validation/test. Earlier observed history may
cross a partition's start only if available at the forecast origin, as required
by the shared protocol. This step creates no forecast examples, features or
baselines.

## Step 3: manifests, fixture and evidence

- [Prepared-data manifest](../../data/manifests/pems-bay-corridor.json): source,
  licence, source/derived dataset identities, prepared full-grid checksum and
  exact windows for both schemes. It validates against the existing
  DatasetManifest contract; no contract fields were added.
- [Synthetic fixture and provenance](../../data/fixtures/pems_bay_corridor_synthetic.md)
  and [fixture manifest](../../data/manifests/pems_bay_corridor_synthetic.json): a
  small invented source-shaped CSV used by tests for preparation, missing-value
  handling, UTC continuity and both splits. No observed readings are committed.
- [TT-030 completion evidence](../../docs/research/RQ2_PREPARATION.md): observed
  per-sensor missingness, split counts/windows, checksums and reproduction commands.

The manifest checksum covers the current prepared Parquet bytes under the pinned
dependencies. If preparation changes or a different Arrow version changes the
serialization, verify the data and regenerate the recorded checksum rather than
silently editing it. Actual data stays under TT_DATA_DIR. No models or baseline
results are produced by this task.

## TT-031: training-only EDA

With the same external TT_DATA_DIR set, run:

```powershell
.venv\Scripts\python -m ml.forecast_speed.eda
```

Only `forecast_speed/splits/70-15-15/train.parquet` is opened. Its window must
match 70/10/20 training in the prepared manifest. The loader applies the UTC
training bounds before analysis and checks the cohort, grid, units and quality
flags. No validation/test files are read. Outputs are under
`docs/research/figures/rq2/`: daily profile, weekday/weekend, sensor correlation
and a weekday/hour peak-period view, plus provenance and paired support counts.
The [notebook](../../docs/research/RQ2_EDA.ipynb) runs the same code.

Clock groups use America/Los_Angeles, including the spring jump. Means ignore
nulls without filling them; absent groups stay unavailable. Daily curves are
per sensor. Weekday/weekend and weekday/hour means weight each nonmissing station
reading equally. Mon–Fri includes weekday holidays. Correlations use pairwise
complete timestamps, with constant or insufficient pairs undefined. Correlation
is descriptive, not causal. The peak view shows speed, not traffic-volume peaks;
no peak-period scoring thresholds or modelling decisions are selected here.

Step 2 also writes `training_audit.json` next to the figures. It describes
missing-value runs, exact flat runs, ranges, the largest adjacent valid changes
and local clock transitions. Nulls break runs and changes; no comparison bridges
a missing reading. These are review cues, not fault diagnoses or exclusion rules.
See [the anomaly/gap notes](../../docs/research/RQ2_ANOMALIES.md) for measured
training-only evidence and limits. The notebook displays the same audit.

The schemes must remain independent during TT-032–TT-034. The
[RQ2 protocol findings](../../docs/research/ML_PROTOCOL.md#observed-training-only-findings)
summarise the training-only daily/day-type patterns, sensor differences,
correlations and quality limits. The notebook includes a reproducible numeric
summary. No model or additional data-cleaning choices are made by these checks.

## TT-032 step 1: origin-time features

Run each experiment track separately with the external TT_DATA_DIR set:

```powershell
.venv\Scripts\python -m ml.forecast_speed.features 70-15-15
.venv\Scripts\python -m ml.forecast_speed.features 70-10-20
```

Only the selected scheme's `train.parquet` is read. Features are stateless:
there are no fitted encoders, scaling, learned means, imputation or selected
features. Any learned preprocessing added later must be fitted on training
only, independently per scheme. The configuration is fixed before validation.

- `speed_lag_0_kmh` is the latest reading available at origin t. Lags 1, 2, 3,
  6 and 12 refer to exact five-minute UTC offsets before t, per station.
- `speed_mean_previous_3_kmh`, `..._6_kmh`, and `..._12_kmh` use strict past
  windows [t-w, t). They exclude the current reading and require every reading
  in the window; any missing history leaves the mean null.
- `hour_sin`, `hour_cos`, `weekday_sin`, `weekday_cos` encode the origin's
  Pacific fractional hour and weekday cyclically, with periods 24 hours and
  seven days. Monday is weekday zero. These dimensionless calendar values are
  known at prediction time, including across daylight-saving transitions.

Every origin remains in the internal ML feature table, with `feature_eligible`
false when required speed history is incomplete. Values stay null; no rows are
silently dropped and no gap is imputed. The first 12 origins per station are
warm-up. The audit separately counts warm-up, missing origins after warm-up and
missing history after warm-up; these categories are disjoint. These are feature
origin counts, not horizon-specific supervised sample counts.

Outputs are `TT_DATA_DIR/forecast_speed/features/<scheme>/train.parquet` and
`feature_audit.json`. The audit records source/licence, training bounds, source
and feature-file checksums, version, configuration and per-station eligibility.
The table is an internal ML representation, not an Observation API payload;
no shared contract is changed. Raw speeds retain km/h units. No targets,
forecast horizons, baselines or validation scores are created in this step.

## TT-032 step 2: direct horizon targets

The same feature commands now also write `train_h3.parquet`, `train_h6.parquet`
and `train_h12.parquet` beside the unchanged training feature table. These are
internal supervised tables for +3/+6/+12 five-minute UTC steps (15/30/60 minutes),
not forecast API responses. They contain observed truth, not predictions.
Run each scheme separately; only its training Observation file is opened.

`build_horizons` pairs each origin with the same station's reading at exactly
`origin_utc + horizon_steps * 5 minutes`. Target membership uses the explicit
half-open partition `[start, end)`: start is included, end excluded. Earlier
history and origins may precede a target partition when those observations were
available at the origin. No training target crosses the training end. Missing,
out-of-partition or unavailable future truth remains null. Origins are retained,
including the final horizon-length tail and feature warm-up rows.

`sample_eligible` requires both complete origin features and a finite in-partition
target. Each horizon is independent; a missing 60-minute target cannot exclude a
valid 15-minute pair. Select model inputs using `FEATURE_NAMES` only: target
values, target partition membership and sample eligibility are never inputs.
Calendar encoding and lag features remain tied to the origin, not the target.

`feature_audit.json` now also records each horizon's minutes, file checksum and
disjoint per-sensor counts: eligible, target outside partition, target missing or
unavailable within partition, and ineligible features with valid target. Source,
licence, version and scheme-specific training bounds remain in the same audit.
No baselines, validation/test reads, predictions or scores are added in step 2.

## TT-032 step 3: persistence and weekly seasonal baselines

`ml.forecast_speed.baselines.build_baselines(times, speeds, stations=...,
scheme=..., label=...)` returns one internal prediction table per horizon
(3/6/12 steps), aligned to the origin/station order used by the feature builder.
Pass the selected scheme's available history only. No fitting or randomness is
involved, and the helper reads no files and accesses no target truth.

- Persistence predicts the origin's speed `y(t)` at every horizon.
- Seasonal persistence predicts `y(t + h - 2016)` for horizon h: the same
  station's reading exactly seven days before the **target**, not before the
  origin. A week is 2,016 five-minute UTC steps, including across Pacific DST.
  This fixed UTC definition does not perform a local-wall-clock week lookup.
- Missing origin/seasonal readings and insufficient history remain null; there
  is no fallback, interpolation or zero filling. All origins remain present.
  The earliest seasonal prediction is at origin step `2016 - h`.

Columns `persistence_speed_kmh` and `seasonal_speed_kmh` contain predictions.
`both_baselines_available` describes only prediction availability; it does not
require future truth or complete model features. A prediction can exist even
when its target lies beyond the supplied history. Step 4 must explicitly join
on scheme, station, origin and horizon, apply target partition membership, and
form one common finite target/model/baseline eligibility mask before scoring.
Report exclusions rather than filling missing baseline predictions.

Predictions from observed inputs carry `forecast_replay`; synthetic tests carry
`synthetic`. Tables include the scheme, source dataset version, baseline version,
UTC origin/target and horizon. They are internal tables, not ForecastResult API
payloads. Step 3 adds no validation/test reads, persisted outputs, metrics,
EvaluationArtifacts or baseline ranking; scoring remains step 4.

## TT-032 step 4: validation scoring

With the external `TT_DATA_DIR` set, run each experiment independently:

```powershell
.venv\Scripts\python -m ml.forecast_speed.validation 70-10-20
.venv\Scripts\python -m ml.forecast_speed.validation 70-15-15
```

Configuration is fixed in `validation.CONFIG` before running either command.
No choices are made using the other scheme's validation results. The runner
reads only the selected scheme's `train.parquet` (up to one week of context)
and `validation.parquet`. Test partitions and the other scheme are not opened.
The Observation reader verifies a complete five-minute station grid and
zero-masked missing values. Its shared `read_training` name is historical;
the caller passes the explicit validation window when reading validation.

This is rolling-origin replay. Earlier validation readings can be history at
later origins. Targets belong to the half-open validation interval, including
the first targets whose origins precede validation; all horizons cover the full
target interval before missingness exclusions. Features and baseline predictions
use only observations available at the origin. There is no fitted preprocessing.

For each horizon, form one common mask requiring a validation target, finite
truth, complete model features and finite persistence/seasonal predictions.
The shared `evaluate_regression` computes MAE, RMSE and R2 overall and per sensor
on identical pairs. Every required sensor must have common pairs; otherwise
the runner fails rather than silently omitting it. There is no ranking or trained
candidate model: persistence is the artifact reference, seasonal its comparator.

Aggregate outputs under `artifacts/forecast_speed/<scheme>/` are:

- `evaluation_baselines_validation.json`: contract-validated EvaluationArtifact,
  labelled `forecast_replay` for observed inputs and `synthetic` for tests.
- `coverage_validation.json`: common-mask counts/checksums, exact configuration,
  source/licence, input/code/protocol hashes and runtime environment. Exclusions
  are disjoint: missing target, then invalid features with valid target, then
  missing baseline with valid target/features. Counts sum to candidates.
- `validation.md`: both baselines for each horizon, overall and every sensor,
  with sample counts and units. No raw observations or per-row predictions.

The mask checksum covers station/origin/target identifiers in scoring order;
later models must disclose any changes in coverage. Peak/off-peak error analysis
remains for TT-034. No test evaluation or model fitting is performed.

## TT-033 step 1: initial direct RF/GBM training

With external `TT_DATA_DIR` set, run each scheme independently:

```powershell
.venv\Scripts\python -m ml.forecast_speed.train 70-10-20
.venv\Scripts\python -m ml.forecast_speed.train 70-15-15
```

`train.run` reads only that scheme's prepared training Observation file. It
builds the existing TT-032 feature/target tables in memory and calls `fit_direct`.
That helper restricts supplied observations to the training interval before
building either features or targets. The existing half-open target boundaries
prevent any fit target from crossing the training end.

Each scheme gets six fresh scalar-output estimators: one Random Forest and one
histogram gradient-boosting regressor per 15/30/60-minute horizon. Each model
pools all approved corridor sensors, using only the 13 ordered `FEATURE_NAMES`.
Sensor IDs, horizon metadata, eligibility flags and future truth are not feature
columns; no new station encoding or preprocessing is introduced. Direct models
predict their own targets, without feeding shorter-horizon predictions forward.

Initial settings are fixed, not selected on validation:

- RF: 64 trees, maximum depth 12, minimum leaf size 5, fixed 20% bootstrap
  sample per tree to bound initial training cost, one worker for deterministic
  prediction accumulation order. All eligible pairs are supplied to `.fit`;
  bootstrap sampling is internal to RF and uses the fixed seed.
- GBM: 100 boosting iterations, 31 maximum leaves, minimum leaf size 20,
  learning rate 0.1. Automatic early stopping is disabled, so no internal
  random validation split is created.
- Both use random seed 42; other parameters retain the pinned scikit-learn
  defaults, and complete `get_params()` values are returned in metadata.

Only finite, `sample_eligible` training pairs are supplied to fitting. No
imputation or upstream row sampling is applied. Metadata reports input-pair
counts/exclusions per horizon and counts
per sensor; training fails if any required sensor has no eligible pairs.
It also records the feature schema, supported sensors, scheme, source/licence,
input checksum and seed. This metadata describes training inputs, labelled
`observed` for PEMS-BAY or `synthetic` for tests; it contains no accuracy claims.

`run` returns `(models, metadata)` for subsequent steps. The CLI prints metadata
and discards in-memory models on exit. Step 1 intentionally writes no models or
manifests: persistent artifact packaging is step 3. Validation/test reads,
hyperparameter search, model selection, scores and baseline comparisons are
not run by this entry point; validation tuning remains step 2.

## TT-033 step 2: fixed validation search

```powershell
.venv\Scripts\python -m ml.forecast_speed.tune 70-10-20
.venv\Scripts\python -m ml.forecast_speed.tune 70-15-15
```

Set external `TT_DATA_DIR` first. The search and tie-breaks were recorded in
[RQ2_MODELS.md](../../docs/research/RQ2_MODELS.md) before either run. Each horizon
tries RF depths 8/12 and GBM leaves 15/31 with step-1 settings and seed unchanged.
Select separately per family, scheme and horizon by validation MAE, then RMSE,
then search order; also record the overall model winner. All trials remain in
the report, including losses to either required baseline. No adaptive search
or cross-scheme transfer of selected settings is allowed.

Only the selected scheme's train/validation files are opened. Models fit only
on training pairs, using shared `training_tables`; no train+validation refit or
automatic early stopping occurs. Validation uses rolling-origin histories.
Source hashes, every station's exclusion counts and scored-key hashes must
match TT-032 before fitting; changed cohorts stop the run. All candidate and
baseline scores use the same mask and shared evaluator.

`artifacts/forecast_speed/<scheme>/tt033/` contains `search_space.json` (written
before trials), `trials_validation.json` (all parameters, scores, winners,
coverage and provenance), and `validation_models.md` (best RF/GBM and both
baselines at every horizon and sensor). Results from observed data are labelled
`forecast_replay`. Existing selection records are never silently overwritten.
The helper returns the best RF/GBM models in memory; the CLI discards them on
exit. These aggregate tuning records do not save model binaries, inference
schema packages or model manifests. That packaging remains step 3, and test
evaluation remains TT-034.

## TT-033 step 3: frozen model packages

```powershell
$env:OMP_NUM_THREADS='2'
.venv\Scripts\python -m ml.forecast_speed.package 70-10-20
.venv\Scripts\python -m ml.forecast_speed.package 70-15-15
```

Set external `TT_DATA_DIR` first. Packaging verifies the frozen search,
selected parameters, training/code/library checksums and training-pair counts,
then refits only the selected RF/GBM configurations on the original training
window. It reads no validation/test Observation files and makes no new selection.
No train+validation refit, new feature processing or score calculation occurs.

Six binaries per scheme are saved under
`TT_DATA_DIR/forecast_speed/models/tt033/<scheme>/`. Each binary uses a unique
scheme/family/horizon model ID. Binaries stay outside Git. A staging directory
is used until all fits, round-trip checks and metadata validation succeed;
existing packages are never silently overwritten.

Each scheme's repository `tt033/model_manifest.json` records source/licence,
model version, source and selection hashes, runtime versions, seed, fitted
parameters, per-sensor training counts, primary model IDs and binary checksums
with portable paths relative to `TT_DATA_DIR`. Its input schema records the
ordered feature names, float64 input matrix, units, missing-value policy,
lags/rolling windows, five-minute cadence and Pacific origin-time encoding.
All supported sensor IDs are explicit. This is internal model metadata, not a
new or modified shared API contract.

For each selected family/horizon, `evaluation_<family>_<minutes>min_validation.json`
exports the existing step-2 metrics and both baselines through the shared
contract-validating writer. These are frozen validation selection results,
associated with deterministic training-only refits; they are not fresh scores
of a test set. Step-2 files retain their original historical scope statements.

`package.load_model` checks feature order/schema, supported sensors, library
versions, local path bounds, checksum, estimator type and parameters. Use only
our trusted local pickle files; checksum validation detects file changes but
does not make an untrusted pickle safe. Save/load prediction equality is
verified on finite training probes; only the probe checksum is recorded.

### Rebuild from the committed frozen selections

The initial packaging commands above are first-build commands. A checkout
already contains tracked model manifests, so rebuilds must use fresh metadata
and binary destinations. With external prepared data in `TT_DATA_DIR`, run:

```powershell
$env:OMP_NUM_THREADS='2'
.venv\Scripts\python -m ml.forecast_speed.package 70-10-20 --output-dir artifacts/forecast_speed/rebuild-tt033/70-10-20 --model-subdir forecast_speed/models/rebuild-tt033/70-10-20
.venv\Scripts\python -m ml.forecast_speed.package 70-15-15 --output-dir artifacts/forecast_speed/rebuild-tt033/70-15-15 --model-subdir forecast_speed/models/rebuild-tt033/70-15-15
```

`--output-dir` controls new manifests/evaluation metadata. `--model-subdir` is
relative to external `TT_DATA_DIR`, and cannot escape it. Both destinations
must be unused; choose a new suffix for another rebuild. Frozen selections are
always read from the original scheme's repository `tt033/` directory, regardless
of the output paths. Original manifests, selections and weights are not changed.
No retuning or validation/test Observation reads occur.

Binary staging is on the external model filesystem; metadata staging is inside
`--output-dir` on its filesystem. Publication uses only same-filesystem renames,
so the data and repository/output may be on different drives. If a metadata
publish raises an error, files published by that attempt and its binary directory
are moved back into their staging locations for cleanup. The manifest is
published last. A failed publish can be retried with the same unused destinations
after rollback; pre-existing manifests, evaluation files and binary directories
are never overwritten. Regression tests simulate cross-device rename rejection
and partial metadata publication failures; they do not require two real drives.

Text provenance normalizes **only CRLF to LF**. Historical frozen source hashes
are checked against the equivalent LF/CRLF byte representations, allowing the
mixed historical snapshots without rewriting the records. Other byte changes,
including whitespace or code edits, still fail. New text provenance fields use
canonical LF hashes and declare their checksum mode; legacy training hashes
are retained separately. Parquet, pickle and prediction-array hashes remain
exact byte checksums. Existing published manifests remain historical records.

### Training repetition and fixed validation sensitivity

With external `TT_DATA_DIR`, run
`.venv\Scripts\python -m ml.forecast_speed.sensitivity` to compare exact UTC-week
pairs across all training sensors and aggregate frozen validation rows without
sensor 404452. Only the common training observations are parsed. If the raw CSV
is available, its checksum is verified and its training prefix is cross-checked.
No models are fit/loaded and no raw validation/test observations are analysed.
Outputs are `artifacts/forecast_speed/tt033_sensor_sensitivity.json` and
`tt033_validation_without_404452.md`. The primary frozen records are not edited.
MAE is pair-weighted and RMSE combines squared errors; group R2 is not averaged.
See [the model report](../../docs/research/RQ2_MODELS.md#sensor-404452-validation-sensitivity)
and the pre-test sensor-handling rule in the RQ2 protocol.

### TT-035 steps 1–2: speed replay endpoint

`POST /api/v1/forecasts` accepts the unchanged `ForecastRequest` contract:
`schema_version: "1.0"`, `label: "forecast_replay"`, `source_id: "pems-bay"`,
an SR-87 `location_id`, `metric: "speed"`, a five-minute `origin_utc` ending
in `Z`, and `horizons_min: [15, 30, 60]`.

Set `TT_DATA_DIR` to the external prepared data and model directory.
`TT_SPEED_FORECAST_SCHEME` selects `70-15-15` (default) or `70-10-20` independently.
The service reads `TT_ARTIFACTS_DIR/forecast_speed/<scheme>/tt033/model_manifest.json`
and `TT_MANIFESTS_DIR/pems-bay-corridor.json`. The prepared Observation file is
`TT_DATA_DIR/forecast_speed/pems-bay-corridor-step1.parquet`; model paths come
only from the trusted package manifest. Data and binary checksums, feature order
and library versions are checked before prediction. No fitting or model selection
takes place in the API.

For each horizon, the frozen `primary_models` entry supplies the direct estimator.
The result's `model_id` lists those three IDs in horizon order, separated by `+`;
`model_version` comes from the package. The data `period` comes from the prepared
dataset manifest. History contains the thirteen five-minute readings from one
hour before the origin through the origin. Features use the same TT-032 builder
and never read future observations. Incomplete required history is refused,
without imputation. Flow remains a TT-044 placeholder.

Origins must lie in the configured scheme's test window from the prepared
manifest's `splits["<scheme>.test"]`, with an inclusive start and exclusive end.
Origins outside this window return HTTP 422 (`unsupported_domain`) before
observation access or model loading. Missing or invalid test-window metadata
fails closed with HTTP 503. Only origin membership is checked: the final test
origin remains available even if its forecast horizons extend past the test end.
Earlier history may come from the preceding partition, without future readings.

### TT-035 step 3: Forecasting page

Open `/forecasting` to select an SR-87 sensor from the map or equivalent dropdown,
then choose a five-minute origin explicitly in UTC and request the three horizons.
The page reads `/api/v1/forecasts/options` for the backend's configured scheme,
supported sensors, dataset attribution and test bounds. It does not select a
different scheme in the browser. Forecasts are requested only on submission.

The existing shared time-series chart shows observed history (with null gaps)
and replay predictions, with model identity/version, recorded data period, UTC
target times and km/h. Changing either input clears the prior result and ignores
any stale in-flight answer. API errors are displayed without made-up forecasts.
Map failure leaves the dropdown available. Flow UI is outside TT-035.

Map positions are the eleven public rows in
`data/fixtures/pems_bay_corridor_stations.json`, derived from `PEMS-BAY-META.csv`
(2017 v5, CC BY 4.0, Zenodo record 5146275). The small metadata sample includes
source provenance and the full source-file checksum; it contains no speed series.
The background map is attributed to OpenStreetMap contributors. No model fits
or real test-set inference were run to build the page in step 3.

### TT-035 step 4: journey checks

From the repository root, run `.venv\Scripts\python -m pytest` for the API and
independent `ForecastRequest`/`ForecastResult` schema checks. Speed API fixtures
use made-up data and tiny saved estimators for both schemes, including boundary
and future-data isolation checks. These are not experimental results.

From `frontend/`, after `npm.cmd run build`, run `npm.cmd run test:e2e`.
The speed browser check uses explicitly synthetic API responses to verify map
selection, UTC inputs, forecast/chart labels, all horizons and error handling
without external data or weights. Forecast payload labels follow the unchanged
replay contract; dataset/model IDs identify the synthetic fixture.

For a real local smoke journey, configure the backend's root `.env` (or environment)
with `TT_DATA_DIR` containing the prepared Parquet and frozen TT-033 weights,
then run from `frontend/`:

```powershell
npx.cmd playwright test --config playwright.speed.config.ts
```

This starts isolated API/web servers on ports 8195/3195 and a temporary database.
It submits one replay forecast at the configured test start using the first
supported sensor, checks the displayed values against the API, and verifies
rejection of the exclusive test end. No fitting, tuning, evaluation metrics or
truth comparisons take place. Use `TT_SPEED_FORECAST_SCHEME` to choose the frozen
package; this command does not select a model. The test blocks remote basemap
tiles but renders the actual MapLibre markers and Recharts chart. Close the test
servers before running the same command again if a prior run was interrupted.

Verified locally on 31 December 2026: repository Ruff passed; full Python suite
reported `531 passed, 13 skipped` (optional CV packages/SUMO unavailable).
Frontend lint, typecheck and production build passed; Vitest reported `62 passed`;
the CI Playwright suite reported `3 passed`. The real speed smoke reported
`1 passed` through the Next proxy and API using the existing `70-15-15` package,
sensor `401129`, origin `2017-06-04T03:35:00Z` and model version
`speed-direct-selected-v1`. It verified the three-horizon replay, thirteen history
rows and exclusive-end rejection, without computing evaluation metrics. Both
schemes are covered by synthetic API tests; the real browser smoke was run only
for `70-15-15`. Initial browser failures were ambiguous test selectors and were
corrected before these successful runs. No model artifacts were changed.

## TT-034: frozen once-only test evaluation

The diagnostic rules were confirmed in chat on 31 December 2026 after validation
and before TT-034 testing. See `docs/research/ML_PROTOCOL.md` and the observed
training-only check in `artifacts/forecast_speed/tt034_training_profile.json`.
Peak uses target-time Pacific weekdays [06:00,10:00); near-missing uses the same
sensor within two hours either side of target retrospectively. Neither group
changes features or eligible rows. Positive flat speeds remain included.

Before reading either test partition, commit and push the protocol, this runner
and its passing synthetic tests. Record the resulting commit as `<freeze-sha>`.
With external `TT_DATA_DIR` configured in `.env` or the environment, run exactly
once per scheme from the repository root:

```powershell
.venv\Scripts\python -m ml.forecast_speed.test_evaluation 70-15-15 --freeze-commit <freeze-sha>
.venv\Scripts\python -m ml.forecast_speed.test_evaluation 70-10-20 --freeze-commit <freeze-sha>
```

The runner first verifies the committed protocol/evaluator, original TT-033
code/manifest provenance, frozen family/horizon choices, source training checksum,
installed library versions and all six weight checksums. It never fits or selects
a model. Only the selected scheme's necessary validation history and test
partition are then parsed. A one-week context supplies the unchanged seasonal
baseline. Target membership, feature completeness, finite truth and both baseline
values define the same scored rows for RF, GBM and both baselines.

The persistent reservation is
`TT_DATA_DIR/forecast_speed/test_evaluation/<scheme>/run.json`. Even a failed
attempt leaves its reservation and blocks a second run. Do not remove the guard
or retry under another output path. Any bug-driven rerun requires disclosure.
External `predictions_<horizon>min.parquet` files preserve keys, truth, all
predictions and fixed diagnostic flags, with checksums in the aggregate report.
Never commit these per-pair files. Later analysis must reuse saved predictions.

Aggregate outputs are under `artifacts/forecast_speed/<scheme>/tt034/`:
`test_results.json` contains group metrics, N and disjoint exclusion counts;
`test_results.md` shows the unchanged all-sensor and fixed without-404452 tables;
six `evaluation_<family>_<horizon>min_test.json` files validate against the shared
EvaluationArtifact contract. The frozen primary model IDs are retained even if
another model or baseline wins on test. There is no test-based ranking or tuning.
The model card and interpretation of error patterns are subsequent task steps.

Both observed-source test runs completed once after protocol/runner freeze
commit `1e02fe752ba0ce262ad5d0b8ce014eb2ce38f209` was pushed. Their run ledgers
record `completed` with that same commit. Pre-test Ruff passed and the full
suite reported `564 passed, 21 skipped` (optional CV packages/SUMO unavailable).
No inference or scoring was repeated to choose a result. Independent sklearn
checks against the saved caches matched all 408 aggregate metric rows; all
12 EvaluationArtifacts passed schema validation and backend artifact discovery.
See `artifacts/forecast_speed/tt034_verification.json` for that cache-only audit.
The primary cohorts contain 85,822 pairs per horizon for 70/15/15 and 114,488
for 70/10/20. Each near-missing subgroup has only 385 pairs; avoid strong claims.
Results are labelled `forecast_replay`, with baseline wins preserved in the
group tables. The original frozen model/selection files were not changed.
