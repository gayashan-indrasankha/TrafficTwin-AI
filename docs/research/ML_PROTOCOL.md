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
| RQ1 / Lasal | Six-node benchmark v1: hold whole demand levels, both closures and all seeds together. v2: held-out factor-space region. | Dummy mean, per-closure constant, training-only piecewise interpolation; MAE/RMSE/R2 per target and closure, seed-noise floor, matched-hardware simulation and inference runtime. |
| RQ2 / Yasith | PEMS-BAY corridor sensors; chronological 70/15/15 and standard 70/10/20, split by target timestamp. | Persistence and same time last week; direct RF/GBM per 15/30/60-minute horizon; MAE/RMSE by horizon, sensor, peak/off-peak, separate artifacts per split. |
| RQ3 / Gayashan | Permitted team clips/manual counts; split by clip or separated intervals, prevent adjacent-frame leakage. | Pretrained RF-DETR default thresholds versus validation-tuned and fine-tuned variants; held-out count MAE by direction/class, relative error and measured processing FPS. |
| RQ5 / Hesara | LargeST corridor flow; freeze chronological train/validation/test boundaries before tuning. Older December collector dates do not apply. | Persistence and training historical mean by time of day; MAE/RMSE by 15/30/60-minute horizon and station. |
| RQ6 / Pasindu | Porto bounded subset; chronological/group splits with dependent trips kept together; features known at trip start. | Training mean by hour and distance / training median speed; which distance is available at trip start is **TO CONFIRM with Pasindu** before this baseline is implemented. MAE/RMSE by trip length and time of day. No realised trip distance, duration or future GPS features as inputs. |

RQ1 follow-up TT-017 is owned by Lasal with Yasith review. Before generating the
benchmark, it must freeze entry wait (`departDelay`), total delay (entry wait +
time loss), journey time (entry wait + duration), completion (arrived/loaded with
zero-demand policy), unfinished-trip handling, v1 demand splits, v2 factor ranges,
Latin hypercube size, held-out region, seed-noise method and baseline-relative
goals. These decisions are **TO CONFIRM in TT-017**, not completed by this template.
Use the actual contract target names (`mean_journey_time_s`, etc.).

RQ4/calibration is not a sixth EvaluationArtifact experiment: the current enum
accepts RQ1/RQ2/RQ3/RQ5/RQ6 only. Reuse this split/leakage/baseline procedure for
FR-CAL-1, compare uncalibrated/calibrated MAE/RMSE and hourly GEH on held-out
same-site observations, and write `CalibrationResult`. Synthetic recovery must be
labelled synthetic; it is not evidence of real-world calibration.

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
