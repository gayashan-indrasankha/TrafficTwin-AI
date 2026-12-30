# TT-031 step 2: speed anomalies and gaps

**Observed · PEMS-BAY SR-87 northbound · common training period only.**
Window: `2017-01-01T08:00:00Z` to `2017-05-08T00:05:00Z`, end exclusive.
Source: Semin Kwak, [PEMS-BAY v5](https://zenodo.org/records/5146275),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

These are descriptive quality notes; the training-only synthesis is in the
[RQ2 protocol findings](ML_PROTOCOL.md#observed-training-only-findings).
No validation/test files or outcomes informed them. No rows, quality
flags, split boundaries or modelling rules were changed.

## Missing readings and clock gaps

- The prepared training grid has 36,481 timestamps per sensor and 401,291
  station slots. Every UTC timestamp is present on the five-minute grid.
- There are 11 null values, one at each station, all at
  `2017-05-06T02:55:00Z` (5 May, 19:55 Pacific daylight time). Each station has
  one missing-value run of one slot. These are masked zero speeds, not absent
  timestamp rows. A direct training-only read of the checksum-matched raw CSV
  confirmed the same 11 station/timestamp zero positions.
- Why all stations report zero together is **TO CONFIRM**. The missing-value
  convention does not establish an outage, closure or stopped-traffic event.
- The local clock advances from `2017-03-12T01:55:00-08:00` to
  `2017-03-12T03:00:00-07:00`. Their UTC times are 09:55 and 10:00: a normal
  five-minute interval. This spring clock jump is not a missing UTC hour and
  must not be filled with synthetic observations.

## Repeated readings and sharp changes to review

The table reports the longest exact positive-value run and largest absolute
change between consecutive valid five-minute readings per station. Missing
readings break both calculations; comparisons never bridge a gap. Flat-run ties
and maximum-change ties select the earliest occurrence. Run length is a count
of slots, not a claim about the duration or cause of a road event.

| Station | Valid slots | Missing slots | Longest missing run (slots) | Longest exact flat run (slots) | Largest adjacent change (km/h) |
|---|---:|---:|---:|---:|---:|
| 401129 | 36480 | 1 | 1 | 108 | 29.45 |
| 401957 | 36480 | 1 | 1 | 155 | 39.59 |
| 404451 | 36480 | 1 | 1 | 31 | 44.90 |
| 400178 | 36480 | 1 | 1 | 31 | 94.15 |
| 401567 | 36480 | 1 | 1 | 31 | 68.56 |
| 404452 | 36480 | 1 | 1 | 6 | 15.45 |
| 401597 | 36480 | 1 | 1 | 29 | 65.66 |
| 400418 | 36480 | 1 | 1 | 28 | 53.75 |
| 400654 | 36480 | 1 | 1 | 4 | 73.71 |
| 400664 | 36480 | 1 | 1 | 9 | 59.22 |
| 404453 | 36480 | 1 | 1 | 21 | 42.65 |

Station 401957's longest exact flat run covers the half-open grid interval
`2017-01-07T19:05:00Z` to `2017-01-08T08:00:00Z`. Station 401129 also has a
long exact run, from `2017-01-04T20:50:00Z` to `2017-01-05T05:50:00Z`.
The largest adjacent change is at station 400178, from
`2017-02-16T15:40:00Z` to `2017-02-16T15:45:00Z`, an increase of 94.15 km/h.
This is a change in detector interval speeds, not vehicle acceleration.

Observed nonmissing training speeds range from 4.83 to 127.94 km/h. Range,
flatness and sharp changes alone do not establish invalid readings. Direct raw
CSV checks confirmed all stations' longest flat runs and largest changes are
present in the published release. Their causes are **TO CONFIRM**; retain them
without clipping, imputation or additional exclusion. These descriptors use no
chosen anomaly cutoff and do not classify any detector as faulty.

## Reproduction and machine-readable evidence

With external TT_DATA_DIR configured, run from the repository root:

```powershell
.venv\Scripts\python -m ml.forecast_speed.eda
```

This reads the same common training file as step 1 and writes
[training_audit.json](figures/rq2/training_audit.json). It contains exact UTC
run bounds, per-station ranges and changes, missing-event membership, the local
clock transition and the training-input checksum. The notebook includes the
audit summary. The additional independent raw check used the source checksum
in `data/manifests/pems-bay.json`, stopped at the training boundary, compared
zero positions and change endpoints, and checked each complete longest flat run.

Synthetic tests cover exact counts, all-missing stations, singleton windows,
flat-run ties, breaks at nulls, adjacency and the DST distinction. No source or
prepared observations were modified. Feature/baseline/model selection and
forecast-performance evaluation remain for later tasks.

## Weekly repetition audit — PR #40 follow-up

**Observed, training only; checked 30 December 2026.** Exact same-sensor
comparisons use a lag of 2,016 five-minute UTC slots. The common training window
has 34,465 candidate pairs per station; one pair is missing, leaving 34,464
finite pairs. Missing pairs are excluded, not filled; equality is exact rather
than a rounded or approximate comparison.

| Sensor | Exact weekly matches | Finite weekly pairs | Exact matches (%) |
|---|---:|---:|---:|
| 401129 | 15102 | 34464 | 43.82 |
| 401957 | 11236 | 34464 | 32.60 |
| 404451 | 1247 | 34464 | 3.62 |
| 400178 | 988 | 34464 | 2.87 |
| 401567 | 1813 | 34464 | 5.26 |
| 404452 | 32585 | 34464 | 94.55 |
| 401597 | 1101 | 34464 | 3.19 |
| 400418 | 840 | 34464 | 2.44 |
| 400654 | 800 | 34464 | 2.32 |
| 400664 | 774 | 34464 | 2.25 |
| 404453 | 723 | 34464 | 2.10 |

Sensor 404452 is unusually repetitive, but it is not perfectly weekly across
the entire training period. Its last unequal weekly target is
`2017-03-19T09:50:00Z`. All 14,281 subsequent finite training pairs match
exactly; missing pairs remain excluded. Other sensors also repeat, especially
401129 and 401957, so exact repetition alone is not a fault diagnosis.

The checksum-matched raw CSV training prefix was cross-checked against all
36,481 prepared training slots per sensor, after the existing mph-to-km/h
conversion and zero mask; they match exactly. The cause of the repetition is
**TO CONFIRM**: these checks cannot distinguish physical behaviour, detector
processing, imputation or release preparation. No source values are changed.
Only the training prefix was parsed; the full raw file was hashed for source
provenance without analysing later periods. No model weights were loaded and
no test outcomes were evaluated.

**Forecast_replay (existing frozen validation records):** zero seasonal
MAE/RMSE for 404452 is recorded
at each horizon in both schemes. The [secondary comparison](../../artifacts/forecast_speed/tt033_validation_without_404452.md)
excludes its scoring targets using frozen per-sensor sufficient statistics;
the original model selection and all-sensor tables remain unchanged. See the
[TT-034 handling rule](ML_PROTOCOL.md#rq2-sensor-404452-pre-test-handling)
fixed before opening test outcomes.

Reproduce with external `TT_DATA_DIR` set:

```powershell
.venv\Scripts\python -m ml.forecast_speed.sensitivity
```

The [machine-readable audit](../../artifacts/forecast_speed/tt033_sensor_sensitivity.json)
records exact counts, source/selection checksums and the raw-prefix verification.
