# RQ5 · SR-87 northbound flow baselines

**Validation replay (`forecast_replay`) · September–October 2019 · 11 stations**

Repeating the latest reading gave the lowest mean absolute error at 15 and
30 minutes. An hour ahead, the weekday/weekend mean reduced MAE by 2.43
vehicles per five minutes compared with persistence. These are the three
references for TT-042. The November–December test period remains held out.

## Primary comparison

Each cell gives **MAE / RMSE** in vehicles per station per five-minute
interval. Lower is better. Each eligible station and time pair has equal
weight. Select by pooled MAE on all eligible targets, then RMSE, then
left-to-right column order, as agreed in [section 9.2](ML_PROTOCOL.md#92-rq5--sr-87-northbound-flow-tt-041-ta-34).

| Ahead | Scored | Persistence | All-days mean | Weekday/weekend mean |
|---|---:|---:|---:|---:|
| 15 min | 192,603 | **23.16 / 34.94** | 43.18 / 63.59 | 35.81 / 54.90 |
| 30 min | 192,548 | **27.49 / 41.83** | 43.18 / 63.58 | 35.81 / 54.90 |
| 60 min | 192,482 | 38.24 / 56.43 | 43.18 / 63.57 | **35.81 / 54.89** |

## Sensitivity to long zero runs

Reuse the same predictions and exclude only targets in a run of at least
12 consecutive zeros on that station's complete validation grid. The
[training analysis](RQ5_EDA.md) fixed this one-hour cutoff. Missing values
break runs. The retrospective flag never enters a forecast or selection.

| Ahead | Removed | Retained | Persistence | All-days mean | Weekday/weekend mean |
|---|---:|---:|---:|---:|---:|
| 15 min | 2,516 | 190,087 | 23.42 / 35.00 | 41.76 / 60.60 | 34.22 / 50.76 |
| 30 min | 2,516 | 190,032 | 27.77 / 41.80 | 41.76 / 60.59 | 34.22 / 50.76 |
| 60 min | 2,516 | 189,966 | 38.56 / 56.33 | 41.75 / 60.58 | 34.22 / 50.75 |

Persistence MAE rose slightly when long zero runs were excluded. Both
historical averages improved. The lowest-MAE method stayed the same at each
horizon. The underlying cause of the zeros is unknown. Validation excludes
Thanksgiving and Christmas, both of which occur in the test window.

## Eligible rows and reproducibility

Start with 193,248 validation station origins per horizon. Apply these
exclusions in column order, counting each origin once across all methods.

| Ahead | Target outside split | Missing target | Missing origin | Incomplete history | Missing mean |
|---|---:|---:|---:|---:|---:|
| 15 min | 33 | 83 | 61 | 468 | 0 |
| 30 min | 66 | 83 | 83 | 468 | 0 |
| 60 min | 132 | 83 | 83 | 468 | 0 |

Use the [TT-040 export](../../ingestion/sensors/README.md) of
[LargeST](../../data/manifests/largest.md) under external `TT_DATA_DIR`.
From the repository root run `python -m ml.forecast_flow.validation`.
The run is deterministic. It reads only the train and validation windows
in the [manifest](../../data/manifests/largest.json).

- Persistence repeats the origin reading. TT-032's shared history code
  requires the current and previous 12 five-minute readings. Earlier
  observed training history is available at the first validation origin.
- Each mean uses January–August non-null counts including zeros for the
  same station and target five-minute Pacific clock slot. The third method
  also matches the target's Monday–Friday or Saturday–Sunday group.
- TT-012 scores all methods on the same rows. The [primary](../../artifacts/forecast_flow/evaluation_validation_all.json)
  and [sensitivity](../../artifacts/forecast_flow/evaluation_validation_without_long_zeros.json)
  artifacts include per-station scores. Persistence occupies the contract's
  reference field at every horizon. [Coverage](../../artifacts/forecast_flow/coverage.json)
  records per-station counts and the selected method for each horizon.

Derived from LargeST v1, Xu Liu et al., [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Only aggregate evidence is included.
