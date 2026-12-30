# RQ2 — TT-033 validation tuning protocol

This search specification is recorded before either scheme's tuning run.
No new model/feature choices may be transferred between the overlapping split
schemes. Fit and select each experiment independently; test files stay unopened.

## Fixed search space

Order is fixed: `rf_d8`, `rf_d12`, `gbm_l15`, `gbm_l31`. The same search is
declared in advance for each horizon and scheme; there is no adaptive expansion.

- RF maximum depth: 8 or 12. Other step-1 settings remain: 64 trees,
  minimum leaf size 5, 20% bootstrap per tree, one worker, random seed 42.
- Histogram GBM maximum leaves: 15 or 31. Other step-1 settings remain:
  100 iterations, learning rate 0.1, minimum leaf size 20, no early stopping,
  random seed 42.
- Full estimator parameters, including pinned-library defaults, are written
  to each scheme's `tt033/search_space.json` before fitting any trials.

For each 15/30/60-minute horizon, select the best RF and GBM independently by
minimum aggregate validation MAE, then RMSE, then recorded search order. Also
record the best model across the four trials by the same rule. Baselines are
reported regardless of whether they beat the selected models. Retain all trial
scores and settings. No train+validation refit is permitted in this protocol.

## Data and scoring

Fit only on the selected scheme's training window using the existing ordered
feature schema and eligible training pairs. All approved sensors are pooled;
there is no new encoding, imputation, scaling or feature selection. Validation
is rolling-origin replay with prior observed history available at each origin.
Target-time membership is half-open and history may precede validation start.

Every candidate and baseline uses the same finite target/complete-feature/
both-baselines mask. Match TT-032 input checksums, per-sensor exclusion counts
and scored-key hashes before fitting. A mismatch stops selection; it must not
silently change the comparison cohort. The shared evaluator supplies MAE/RMSE/R2
overall and per sensor. Nonfinite model predictions fail instead of changing
the mask. Validation selection scores are not unbiased test estimates.

Outputs under `artifacts/forecast_speed/<scheme>/tt033/` are the declared search,
all trial results/selections/provenance and the model-versus-baseline table.
These are aggregate tuning records, not saved model packages. Model binaries,
feature-schema packages and model manifests remain step 3; test evaluation
remains TT-034. No contracts or dependencies are changed.

## Reproduction

Set external `TT_DATA_DIR`, then run each track separately from the repository
root. Real-data runs use two OpenMP threads for GBM compute; RF remains serial.

```powershell
$env:OMP_NUM_THREADS='2'
.venv\Scripts\python -m ml.forecast_speed.tune 70-10-20
.venv\Scripts\python -m ml.forecast_speed.tune 70-15-15
```

Each command emits labelled per-trial progress. Selection records are not
silently overwritten. CLI models are discarded on exit; step 3 will refit only
the frozen selected configurations on the original training data for packaging.

## Completed validation search

Label: `forecast_replay`. These are validation selection estimates on recorded
PEMS-BAY speeds, not live data or final test results. Each scheme fitted its
own trials and made its own selections with the preregistered configuration;
no settings were changed after viewing either scheme's results.

All four candidates were fitted at each horizon: twelve trials per scheme.
Each independently selected `rf_d12` and `gbm_l31` at every horizon. The RF
candidate also has the lowest model MAE at every horizon, so it is recorded
as the overall model winner under the declared rule. This does not select a
model over a better baseline: baseline losses remain visible below.

Aggregate MAE, in km/h:

| Scheme | Horizon (min) | Selected RF | Selected GBM | Persistence | Seasonal |
|---|---:|---:|---:|---:|---:|
| 70/10/20 | 15 | 2.084758 | 2.102402 | 2.527605 | 3.187803 |
| 70/10/20 | 30 | 2.893983 | 2.962011 | 3.798989 | 3.187898 |
| 70/10/20 | 60 | 3.747804 | 3.827061 | 5.868233 | 3.187991 |
| 70/15/15 | 15 | 2.057890 | 2.073153 | 2.461194 | 3.549783 |
| 70/15/15 | 30 | 2.818662 | 2.882143 | 3.614608 | 3.549847 |
| 70/15/15 | 60 | 3.590666 | 3.668137 | 5.378975 | 3.549909 |

Both selected model families have lower aggregate MAE/RMSE than both baselines
at 15 and 30 minutes in each scheme. Seasonal persistence has lower MAE than
both selected models at 60 minutes in both schemes; those models have lower
RMSE. The MAE-based selection rule is retained. No additional search was run
to reverse a baseline win, and no claim is made that every sensor improves.

The full comparison tables include MAE/RMSE/R2 and sample counts for both
selected families, both baselines, all horizons and all 11 sensors:

- [70/10/20 validation table](../../artifacts/forecast_speed/70-10-20/tt033/validation_models.md)
- [70/15/15 validation table](../../artifacts/forecast_speed/70-15-15/tt033/validation_models.md)

Each table has 144 rows including overall summaries. Every model/baseline uses
57,276 common pairs per horizon in 70/10/20, and 85,942 in 70/15/15. Cohort
counts and scored-key hashes match TT-032 exactly. Counts can match across
horizons even when excluded target timestamps differ.

Complete trial settings, scores, family/overall selections and provenance are
in the [70/10/20 selection record](../../artifacts/forecast_speed/70-10-20/tt033/trials_validation.json)
and [70/15/15 selection record](../../artifacts/forecast_speed/70-15-15/tt033/trials_validation.json).
The adjacent `search_space.json` files preserve full parameters written before
trial fitting. Source/licence and input/code/library hashes are retained; raw
data and per-row predictions are not committed.

## Verification and scope

```text
.venv\Scripts\python -m ruff check .
All checks passed!

.venv\Scripts\python -m pytest -q tests/test_speed_tune.py tests/test_speed_train.py
14 passed in 21.85s

.venv\Scripts\python -m pytest
382 passed, 7 skipped in 42.95s
```

All skipped tests require SUMO, which is unavailable. Tests cover training-only
fit matrices/targets, hand-computed selection tie-breaks, shared validation
cohorts, retained baseline wins, pre-fit search records, overwrite guards and
rejection of test/other-scheme reads. Independent real-data checks verified
source-based scoring masks and hashes, TT-032 baseline scores, selected trial
minima, model per-sensor/overall aggregation, R2 identities and input/code hashes.
Those checks validate metric consistency; they do not constitute a test-set
evaluation or a second model-performance experiment.

Step 2 produced the required validation tables for both schemes, all three
horizons and all 11 sensors. Its immutable trial records retain the original
scope statement that model packaging was pending. Step 3 is documented below.

## Step 3 — model packaging

The step-2 CLI discarded fitted weights. Packaging refits only the already
selected configurations, using the original training window, seed and library
versions. It verifies source, code, search and selection provenance and counts
before saving. There is no train+validation refit, new search, validation-data
reread or test-data read. Frozen validation metrics are exported without being
recalculated, so these remain selection results rather than new evaluations.

Reproduction with external `TT_DATA_DIR` set:

```powershell
$env:OMP_NUM_THREADS='2'
.venv\Scripts\python -m ml.forecast_speed.package 70-10-20
.venv\Scripts\python -m ml.forecast_speed.package 70-15-15
```

Those are the initial-build commands; the tracked model manifests now make
them refuse overwrite on a fresh checkout. To rebuild from the frozen
selection into unused locations, use these commands instead:

```powershell
$env:OMP_NUM_THREADS='2'
.venv\Scripts\python -m ml.forecast_speed.package 70-10-20 --output-dir artifacts/forecast_speed/rebuild-tt033/70-10-20 --model-subdir forecast_speed/models/rebuild-tt033/70-10-20
.venv\Scripts\python -m ml.forecast_speed.package 70-15-15 --output-dir artifacts/forecast_speed/rebuild-tt033/70-15-15 --model-subdir forecast_speed/models/rebuild-tt033/70-15-15
```

Metadata goes to `--output-dir`; binary paths are relative to external
`TT_DATA_DIR` under `--model-subdir`. Use new suffixes if these already exist.
The original scheme's committed selections are read separately and remain
unchanged. Text provenance normalizes only CRLF to LF; the mixed historical
LF/CRLF digests remain valid, but genuine content changes fail. New text hashes
are canonical LF, with legacy hashes explicitly identified. Binary data,
weights and prediction-array checks remain byte-exact. No retuning or test
evaluation is required. See the [rebuild instructions](../../ml/forecast_speed/README.md#rebuild-from-the-committed-frozen-selections).

The pre-tuning quality decision was to retain positive flat-speed runs without
an exclusion cutoff, as recorded in the [training-only anomaly notes](RQ2_ANOMALIES.md#repeated-readings-and-sharp-changes-to-review).
No numeric peak-hour scoring window was fixed or used for these validation
results. The [RQ2 rule-status clarification](ML_PROTOCOL.md#rq2-quality-and-peak-rule-status-before-tt-034)
distinguishes those historical decisions from peak/flat-run diagnostic choices
that must be confirmed and frozen before TT-034 test outcomes are inspected.

Model binaries are stored only under
`TT_DATA_DIR/forecast_speed/models/tt033/<scheme>/`. Each scheme has six binary
files: selected RF and GBM at every horizon. Each filename contains its scheme,
family and horizon. Existing packages are not silently overwritten.

The repository contains a [70/10/20 model manifest](../../artifacts/forecast_speed/70-10-20/tt033/model_manifest.json)
and [70/15/15 model manifest](../../artifacts/forecast_speed/70-15-15/tt033/model_manifest.json).
Each manifest describes all six models and records source/licence, version,
input and binary checksums, split windows, parameters, seed, runtime versions,
per-sensor training counts and relative binary paths. It also records the
13-feature input schema in exact order, float64 dtype, units, missing-value
policy, lag/window definitions, UTC cadence, Pacific calendar convention and
all 11 supported sensor IDs. This internal model format changes no shared
contract. The recorded primary models are the validation-selected RF models;
selected GBM models remain available for comparison.

Save/load predictions are checked for exact equality on finite training probes.
Only the probe prediction checksum is published. The loader checks features,
supported sensors, runtime versions, path containment, binary checksum,
estimator type and parameters. Only trusted local pickles are supported.

Each scheme also contains six `evaluation_<family>_<minutes>min_validation.json`
files, written through the shared EvaluationArtifact validator. They preserve
the frozen model and both baseline metrics, including the seasonal baseline's
lower aggregate MAE at 60 minutes. They reference their binary checksum and
model manifest. No model refit score is invented or described as test evidence.

Packaging checks:

```text
.venv\Scripts\python -m ruff check .
All checks passed!

.venv\Scripts\python -m pytest -q tests/test_speed_package.py
12 passed in 3.91s

.venv\Scripts\python -m pytest
394 passed, 7 skipped in 47.37s
```

Skipped tests require unavailable SUMO. Packaging tests cover external storage,
train-only reads, save/load checks, frozen score export, source/parameter drift,
feature/sensor/version/path/checksum rejection and overwrite prevention. An
initial negative-test fixture shared parameter dictionaries unlike real JSON;
the fixture was corrected without changing the rejection assertion.

Test evaluation remains TT-034. Human verification of AI assistance is
TO CONFIRM pending human review.

## TT-033 completion evidence

- **Validation table: models vs baselines, three horizons, at least five sensors.**
  Both linked validation tables cover selected RF/GBM models, persistence and
  seasonal persistence at 15/30/60 minutes for all 11 sensors, using the same
  TT-032 cohorts. The seasonal baseline's 60-minute MAE wins are retained.
- **Artifacts and manifests saved.** Both schemes have six external model
  binaries, a repository model manifest with the exact feature schema and
  supported sensors, and six contract-valid validation EvaluationArtifacts.
  Final read-back audits loaded all twelve binaries, matched all probe hashes,
  verified source/selection/manifest checksums and compared every exported
  model/baseline metric with the unchanged frozen validation rows. No pickle
  files are present under repository `artifacts/forecast_speed/`.

Both implementation criteria are met locally. Human review and merge remain
pending. No further tuning or test-set evaluation was performed.

## PR reproducibility follow-up

The original frozen text digests used different per-file newline conventions.
Rebuild verification now accepts LF/CRLF-equivalent text only, without editing
either frozen selection record. Tests use both committed records and simulate
uniform LF and CRLF checkouts, rejecting genuine code/manifest edits. An
end-to-end synthetic rebuild succeeds into fresh destinations despite existing
manifests/weights; source records remain unchanged. Binary line-ending changes
and destination escapes are rejected.

```text
.venv\Scripts\python -m ruff check .
All checks passed!

.venv\Scripts\python -m pytest -q tests/test_speed_package.py
20 passed in 6.99s

.venv\Scripts\python -m pytest
402 passed, 7 skipped in 48.96s
```

The skips require SUMO. Only synthetic fit/save/load tests were run for this
follow-up; the real-data rebuild commands above were not run. No real-data
refits, existing external-weight loads, retuning or test-set evaluation were
performed. Existing frozen metrics, model manifests and external weights were
not modified.

## Cross-filesystem publication follow-up

Binary staging stays on the external data filesystem; metadata staging now
lives inside the output directory on its own filesystem. All publication and
rollback renames remain on their respective filesystems. The manifest is
published last. Metadata publication errors roll back files from that attempt
and the published binary directory, allowing retry with the same destinations.
Pre-existing binaries, manifests and evaluation files remain protected.

Regression tests emulate cross-device rename rejection during an end-to-end
synthetic rebuild. They also inject failures after partial evaluation-file
publication and during final manifest publication, verify rollback, retry the
same destinations successfully and check existing-content preservation.

```text
.venv\Scripts\python -m ruff check .
All checks passed!
.venv\Scripts\python -m pytest -q tests/test_speed_package.py
25 passed in 6.91s
.venv\Scripts\python -m pytest
407 passed, 7 skipped in 51.54s
```

The skips require SUMO. No physical two-drive test, real-data refit, retuning,
existing external-weight load or test-set evaluation was run for this fix.
Peak-hour diagnostic definitions must still be frozen before any TT-034 test
outcomes are viewed; no new hours or scoring rules were selected here.

## Sensor 404452 validation sensitivity

**`forecast_replay`; post-selection sensitivity, fixed 30 December 2026 before
TT-034 test outcomes are opened.** The primary all-sensor table above and all
frozen trial/model/evaluation files remain unchanged. No models were retrained,
loaded or reselected for this follow-up.

**Forecast_replay:** the frozen records show exactly zero seasonal MAE/RMSE for 404452 at every
horizon in both schemes: 5,196 scored pairs per horizon in 70/10/20 and 7,802
in 70/15/15.

**Observed:** the [training-only audit](RQ2_ANOMALIES.md#weekly-repetition-audit--pr-40-follow-up)
found 32,585 exact weekly matches out of 34,464 finite pairs (94.55%) for this
sensor, with all 14,281 finite pairs after its last training mismatch matching.
It is unusually repetitive, not perfectly weekly across all training data.
Other sensors also repeat; see the full comparison in the audit. Cause is
**TO CONFIRM**; no detector-fault or synthetic-origin diagnosis is established.

**Forecast_replay — second table:** MAE in km/h, excluding only 404452's scoring targets. The same
frozen predictions and per-sensor cohorts are used, leaving 10 sensors:

| Scheme | Horizon (min) | Pairs | Selected RF | Selected GBM | Persistence | Seasonal |
|---|---:|---:|---:|---:|---:|---:|
| 70/10/20 | 15 | 52080 | 2.232520 | 2.246913 | 2.715660 | 3.505848 |
| 70/10/20 | 30 | 52080 | 3.094978 | 3.154521 | 4.076337 | 3.505953 |
| 70/10/20 | 60 | 52080 | 4.002825 | 4.053730 | 6.289420 | 3.506055 |
| 70/15/15 | 15 | 78140 | 2.204381 | 2.216286 | 2.644176 | 3.904216 |
| 70/15/15 | 30 | 78140 | 3.014761 | 3.069390 | 3.876006 | 3.904286 |
| 70/15/15 | 60 | 78140 | 3.833484 | 3.883093 | 5.754393 | 3.904354 |

Without this sensor, both selected model families have lower 60-minute MAE than
seasonal persistence for 70/15/15, reversing the all-sensor comparison. Seasonal
still has lower 60-minute MAE for 70/10/20. This demonstrates sensitivity of the
aggregate conclusion; it does not change the frozen model selection.

[The complete secondary table](../../artifacts/forecast_speed/tt033_validation_without_404452.md)
also reports RMSE. It is reconstructed from sufficient statistics:
`MAE = sum(n_s * MAE_s) / sum(n_s)` and
`RMSE = sqrt(sum(n_s * RMSE_s**2) / sum(n_s))`. Per-sensor R2 is not averaged;
aggregate R2 is omitted because the frozen rows lack target moments. This is a
scoring sensitivity: models were still trained with all 11 sensors, including
404452, so it is not a clean-data retraining experiment or a new selection set.

Reproduce using external `TT_DATA_DIR`:

```powershell
.venv\Scripts\python -m ml.forecast_speed.sensitivity
```

The [machine-readable report](../../artifacts/forecast_speed/tt033_sensor_sensitivity.json)
contains training/raw-source checksums, finite pair counts, the training-prefix
cross-check and frozen validation record checksums. No raw validation/test
observations are used to construct the secondary table.

The [pre-test handling rule](ML_PROTOCOL.md#rq2-sensor-404452-pre-test-handling)
preserves the primary benchmark, requires this fixed 10-sensor sensitivity and
separate 404452 reporting in TT-034, and prohibits further selection or adaptive
sensor exclusions from test outcomes. Test evaluation is not started here.
Peak-hour diagnostics still need their definition frozen before test access.

Search limitation: `rf_d12` and `gbm_l31` are the largest settings explored and
won each within-family comparison. Better settings may exist outside this
bounded search. No broader search was declared or run in response to this
sensitivity, and no global optimality is claimed.

Verification of this follow-up:

```text
.venv\Scripts\python -m ruff check .
All checks passed!
.venv\Scripts\python -m pytest -q tests/test_speed_sensitivity.py
7 passed in 0.59s
.venv\Scripts\python -m pytest
452 passed, 10 skipped in 40.91s
```

The audit command above was run with external `TT_DATA_DIR`; its labelled JSON
and Markdown outputs are linked above. Skips are seven SUMO tests
and three optional-CV test modules because the local CV packages are absent;
merged CI installs the pinned `cv` extra. Source-based weekly counts were
cross-checked, and all secondary MAE/RMSE rows were independently recomputed
from the frozen sensor rows. No original model, selection or evaluation record
changed. Main was merged into the task branch with every AI-use table row from
both parent histories retained. No TT-034 evaluation was started.
