# TT-030: prepared SR-87 northbound speeds

**Observed · PEMS-BAY 2017 v5 · verified on 27 December 2026.**

The [accepted TT-007 corridor](../decisions/ADR-006-corridor.md) supplies all
11 selected sensors. No LargeST flow or other geography was joined. The raw
CSV and prepared files remain outside Git under `TT_DATA_DIR`.

## Provenance and reproduction

Semin Kwak, [PEMS-BAY and METR-LA in csv, v5](https://zenodo.org/records/5146275),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: select the
SR-87 cohort, convert mph to km/h, align UTC intervals, mask zero speeds as
missing, and create chronological partitions. This is recorded data, not live.

- Source CSV checksum: `sha256:c39dc8f5f3a7f1e9e9deeab1f3fdfa7b87d2b4e45b4075d4c3bd3c62c3051ef2`.
- Prepared full-grid checksum: `sha256:58be4f7bdc4d0f5639084c2020b2b94270e3fe00b999b3d0520840be1d9f953e`.
- [Prepared manifest](../../data/manifests/pems-bay-corridor.json).
- The original [source manifest](../../data/manifests/pems-bay.json) is unchanged;
  its unsplit status and suspect-zero policy describe TT-040 ingestion, not this
  derived modelling copy. Observation `dataset_version` retains that source ID;
  the prepared manifest has its own derived dataset ID.

From the repository root, using pinned dependencies:

```powershell
$env:TT_DATA_DIR = 'C:\path\to\TrafficTwin-data'
.venv\Scripts\python -m ml.forecast_speed.prepare
.venv\Scripts\python -m ml.forecast_speed.splits
```

The checksum in the prepared manifest covers
`forecast_speed/pems-bay-corridor-step1.parquet`. The external missingness and
split-audit JSON files record source provenance, counts, rounding and boundaries.
Each scheme's three Parquet files reconstruct the complete prepared table
exactly when concatenated in chronological order.

## Observed missingness per sensor

Each sensor has 52,116 expected five-minute slots. Source missing includes gaps,
blanks and invalid readings before zero masking. No such slots occurred in this
release's selected cohort. Zero values become null; their rows are retained.

| Sensor | Expected | Source missing | Zeros masked | Prepared missing | Prepared valid |
|---|---:|---:|---:|---:|---:|
| 401129 | 52116 | 0 | 2 | 2 | 52114 |
| 401957 | 52116 | 0 | 2 | 2 | 52114 |
| 404451 | 52116 | 0 | 3 | 3 | 52113 |
| 400178 | 52116 | 0 | 2 | 2 | 52114 |
| 401567 | 52116 | 0 | 2 | 2 | 52114 |
| 404452 | 52116 | 0 | 3 | 3 | 52113 |
| 401597 | 52116 | 0 | 2 | 2 | 52114 |
| 400418 | 52116 | 0 | 2 | 2 | 52114 |
| 400654 | 52116 | 0 | 2 | 2 | 52114 |
| 400664 | 52116 | 0 | 2 | 2 | 52114 |
| 404453 | 52116 | 0 | 3 | 3 | 52113 |
| Total | 573276 | 0 | 25 | 25 | 573251 |

The original TT-040 suspect flags and raw CSV are unchanged. A read-back audit
matched every prepared missing station/timestamp pair to a zero in the source.
There were no duplicate timestamps or unresolved wall times. The spring local
clock jump is continuous in UTC and does not create a missing hour here.

## Observed chronological partitions

Intervals are UTC, start-inclusive/end-exclusive. Counts operate on the full
time grid before excluding null targets. All sensors share the same boundaries.
Training and test sizes use Python `round(N * ratio)`; validation receives the
remainder. This defines the ratio schemes on source slots, not a claim of
identical forecasting windows or preprocessing to published model benchmarks.

| Scheme | Partition | Start UTC | End UTC (exclusive) | Slots per sensor | Rows | Missing |
|---|---|---|---|---:|---:|---:|
| 70/15/15 | train | 2017-01-01T08:00:00Z | 2017-05-08T00:05:00Z | 36481 | 401291 | 11 |
| 70/15/15 | validation | 2017-05-08T00:05:00Z | 2017-06-04T03:35:00Z | 7818 | 85998 | 3 |
| 70/15/15 | test | 2017-06-04T03:35:00Z | 2017-07-01T07:00:00Z | 7817 | 85987 | 11 |
| 70/10/20 | train | 2017-01-01T08:00:00Z | 2017-05-08T00:05:00Z | 36481 | 401291 | 11 |
| 70/10/20 | validation | 2017-05-08T00:05:00Z | 2017-05-26T02:25:00Z | 5212 | 57332 | 3 |
| 70/10/20 | test | 2017-05-26T02:25:00Z | 2017-07-01T07:00:00Z | 10423 | 114653 | 11 |

Files are `forecast_speed/splits/<scheme>/<partition>.parquet` under TT_DATA_DIR.
Each preserves the Observation schema. No split column was added to the contract.
Future supervised examples must be assigned by target timestamp. Only history
available at the forecast origin may be used, with training-only preprocessing.

## Limits and acceptance evidence

- Prepared data and manifest; split boundaries recorded: the external prepared
  file and six partitions exist, the prepared manifest records their windows,
  and read-back checks showed exact reconstruction without row loss or overlap.
- Missingness table per sensor: recorded above and in the external step-1 JSON.
- The committed [synthetic fixture](../../data/fixtures/pems_bay_corridor_synthetic.md)
  tests preparation and both splits; it is not observed-data evidence.
- No EDA of speed distributions, feature construction, baseline fitting, tuning
  or model/test performance evaluation is part of TT-030. Missing source slots
  are not horizon-specific excluded-target counts; those depend on later rules.
- TT-030 was reviewed and merged through [PR #29](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/29).
  This page records data preparation only; later EDA and modelling have separate evidence.
