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
