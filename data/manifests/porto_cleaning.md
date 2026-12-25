# Porto GPS cleaning and features (TT-061)

This step uses the bounded observed Porto subset from TT-060. The input and
derived files stay under `TT_DATA_DIR/porto/` outside Git. Reproduce from the
repository root after setting `TT_DATA_DIR` to that external folder:

```powershell
.venv\Scripts\python -m ingestion.gps.clean --source "$env:TT_DATA_DIR\porto\porto_2013_07_08.csv" --features "$env:TT_DATA_DIR\porto\porto_2013_07_08_features_v2.csv" --aggregates "$env:TT_DATA_DIR\porto\porto_2013_07_08_aggregates_v2.jsonl"
```

## Rules

- Parse `POLYLINE` as ordered WGS84 `[longitude, latitude]` pairs. Reject malformed
  paths, coordinates outside valid global bounds, and paths with fewer than two
  points. A repeated coordinate represents 15 seconds stopped; it is retained
  in the time calculation.
- Duration is `(point_count - 1) * 15` seconds. Distance is the sum of Haversine
  segment distances using an Earth radius of 6,371.0088 km. Mean trip speed is
  distance divided by duration. No measured route distance is used as a
  start-time predictor.
- Drop the whole trip if any 15-second segment exceeds 1 km (GPS jump) or
  160 km/h (impossible taxi speed). The jump rule takes priority. Drop trips
  shorter than 0.01 km of accumulated movement. These are conservative quality
  rules, not a claim that every retained trip is perfectly measured. No missing
  path is repaired or filled with zero.
- Retain start-known model features: origin cell (0.01-degree grid), UTC hour,
  UTC weekday, call type and taxi stand. Empty taxi stand values remain empty.
  The external feature file also holds `duration_s`, `distance_km` and
  `mean_speed_kmh` as **post-trip targets or diagnostics**. Do not feed those
  post-trip values into a trip-start prediction model.
- For the route-aware prediction contract, the external feature file also
  stores `destination_cell`, derived from the last recorded GPS point of a
  completed historical trip. This is a training input only when the same
  destination cell is supplied by the user before inference. It must not be
  inferred from an unfinished trip's future GPS positions.
  The v2 feature column is named `origin_cell` to match the prediction
  contract. TT-062 must train with the contract inputs (origin, destination,
  departure-derived time features); `call_type` and `taxi_stand_id` remain
  recorded metadata until the contract explicitly accepts them.
- Group valid trips by origin cell and departure UTC hour. Publish mean trip
  speed and trip count in `GpsAggregate` JSONL only for groups containing at
  least five trips. Sparse groups are suppressed. No individual trajectory or
  trip ID appears in the aggregate file.

Each rejected trip receives one primary reason in processing order. This is a
recorded-data cleaning step, not a chronological train/validation/test split.
Splits and model baselines are handled in TT-062. The data remain limited to
Porto taxis; trip counts do not estimate all-vehicle traffic flow. The
five-trip threshold limits sparse aggregate exposure but is not an anonymity
guarantee. Real trip features and identifiers stay outside the repository.

## Measured run on 24 December 2026

The counts and checksums below describe the original TT-061 v1 output,
before `destination_cell` was added.

| Outcome | Trips or groups | Label |
|---|---:|---|
| Input trips | 271,499 | observed |
| Kept trips | 239,615 | observed |
| Removed: GPS jump | 5,711 | observed |
| Removed: impossible segment speed | 21,070 | observed |
| Removed: near-zero distance | 802 | observed |
| Removed: fewer than two points | 4,301 | observed |
| Cell/hour groups published | 14,104 | observed |
| Trips contributing to published groups | 157,659 | observed |
| Cell/hour groups suppressed for low count | 44,549 | observed |

The input subset SHA-256 was
`8967fecccce647c3af69018af0dffcdeeb9fb72a6302a2a341ac584acfd64d52`.
The external feature CSV SHA-256 is
`8819b7998c8c60b8a85a6c6dfc3686b9999dc9aa035c246af641213d17a010d8`.
The external aggregate JSONL SHA-256 is
`4de45e85ddda507bd4af2fd7ba2ad39aa04b9233cb903e067cfd776e44465131`.

## Revised feature run on 25 December 2026

The same observed subset was cleaned with `destination_cell` added. It kept
239,615 of 271,499 trips (observed), with the same rejection counts and
aggregate counts as v1 (observed). The new external feature CSV SHA-256 is
`5c560395b65a881b50b9401c0e919a8731fabd9fa8eea62802e2db4c901c610c`.
Its manifest is `porto_clean_features_v2.json`. The aggregate JSONL content
checksum remains `4de45e85ddda507bd4af2fd7ba2ad39aa04b9233cb903e067cfd776e44465131`.
No split or model evaluation was run; TT-062 must define the chronological
split and check that destination is provided at prediction time.
The two derived datasets have separate manifests in this directory. The
source subset and its manifest are in TT-060 PR #9, which must merge before
this TT-061 work is proposed for merge.
