# SR-87 northbound sensor ingestion (TT-040)

From the repository root install `python -m pip install -e ".[dev]"`.
Set the **environment variable** `TT_DATA_DIR` to the external directory
containing the uncompressed source files. The CLI does not load .env itself.
Each command works independently and verifies the source SHA-256 before reading.

```sh
python -m ingestion.sensors.run largest
python -m ingestion.sensors.run pems-bay
```

- [LargeST](../../data/manifests/largest.md), Xu Liu et al., CC BY-NC 4.0.
  Use `ca_his_raw_2019.h5` and select stations by ID. Flow is vehicles per five minutes.
- [PEMS-BAY.csv](https://zenodo.org/records/5146275), Semin Kwak, v5,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the
  [manifest](../../data/manifests/pems-bay.json). Convert mph to km/h by
  multiplying by 1.609344. The source units and DST gap are documented in
  [the feasibility study](../../docs/discovery/FEASIBILITY_AND_DATA.md).

Each run replaces its own `sensors/<dataset_id>.parquet` and
`sensors/<dataset_id>.completeness.json` under TT_DATA_DIR. Keep them outside Git.
Each row follows [Observation](../../contracts/Observation.schema.json).
Station IDs overlap across years. Keep each dataset separate.

## Interpreting the output

Use half-open release windows and a five-minute UTC grid. Out-of-order records
are sorted. Identical duplicates after cleaning collapse to one. Conflicting
duplicates, off-grid timestamps and wrong station headers stop the export.

Naive timestamps are interpreted as America/Los_Angeles. This is an assumption
for LargeST, whose file has no timezone metadata. The 2017 spring clock jump
is continuous in UTC. In 2019 the regular local index includes 12 nonexistent
spring times and 12 ambiguous fall times. We exclude those 24 source timestamps
without guessing a UTC offset. Both possible fall hours remain missing
(24 slots per station). Verify the publisher's DST convention before calibration.

Missing intervals, blanks, negative or nonfinite readings become null with
flag `missing`. Zero stays numeric and is flagged `suspect` for inspection.
Positive finite values are `valid` under these basic rules. Completeness
counts non-null readings including suspect readings divided by expected slots.
It measures coverage only. The adapter does no imputation, training or splitting.

## Observed coverage on 25 December 2026

Each station has 105,120 expected flow slots in 2019 and 52,116 expected
speed slots in January–June 2017. Neither source had duplicate timestamps.
All speed slots were present. Counts below were checked against both Parquet files.

| Station | Flow valid | Flow suspect | Flow missing | Speed valid | Speed suspect |
|---|---:|---:|---:|---:|---:|
| 401129 | 104897 | 170 | 53 | 52114 | 2 |
| 401957 | 103815 | 1254 | 51 | 52114 | 2 |
| 404451 | 105063 | 8 | 49 | 52113 | 3 |
| 400178 | 104468 | 605 | 47 | 52114 | 2 |
| 401567 | 105055 | 8 | 57 | 52114 | 2 |
| 404452 | 103142 | 1931 | 47 | 52113 | 3 |
| 401597 | 105060 | 8 | 52 | 52114 | 2 |
| 400418 | 104911 | 165 | 44 | 52114 | 2 |
| 400654 | 104130 | 945 | 45 | 52114 | 2 |
| 400664 | 104997 | 76 | 47 | 52114 | 2 |
| 404453 | 100802 | 4266 | 52 | 52113 | 3 |
| Total | 1146340 | 9436 | 544 | 573251 | 25 |

Station 404453 has the most zero-flow readings. Inspect them before modelling.
No claim is made that a zero indicates a broken detector.

## Observed checks after PR #19

### LargeST clock check for TT-041

In the raw 2019 HDF5 file, all 132 cells for the 11 SR-87 stations at
02:00 through 02:55 on 10 March were NaN. Both adjacent hours had 132
positive readings each. The source keeps the skipped hour as empty slots.

Compare the ten weekdays from 25 February through 8 March with the ten
from 11 through 22 March. For each five-minute local clock time from 05:00
through 09:55, average flow across days and stations, retaining measured
zeros. Both corridor profiles peaked at **05:40**. Eight of 11 stations
also kept the same individual peak time. The Pearson correlation between
the corridor profiles was 0.982 at matching times, versus 0.735 and 0.302
when comparing with the later period one hour earlier and later, respectively.
The evidence supports Pacific wall time across the spring transition.
It does not resolve the repeated autumn hour or establish the source timezone
independently. Keep the existing DST exclusions for now.

### PEMS-BAY zero speeds for TT-030

**Treat zero PEMS-BAY speeds as missing in TT-030.** Mask them before
building features, baselines or targets and report excluded targets.
Keep the TT-040 observation and its suspect flag for auditing. This rule
applies only to speed from PEMS-BAY. LargeST flow has its own quality rules.

All 25 zero speeds matched between the source CSV and Parquet by station
and timestamp. Times below are Pacific local time in 2017.

| Date and time | Stations reporting zero speed |
|---|---|
| May 5, 19:55 | All 11 |
| May 9, 20:35 | 404451, 404452, 404453 |
| June 15, 01:00 | All 11 |
