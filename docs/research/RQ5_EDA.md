# SR-87 northbound flow patterns

**Observed · LargeST 2019 · January–August training window only**

Across 11 stations, mean weekday flow was **202.33** vehicles per station
per five minutes, compared with **181.99** on weekends. The biggest
difference was early in the morning. During the 06:00 hour, the weekday
mean was 269.86 versus 95.37 on weekends. By noon the order reversed
(272.24 versus 298.80). The highest hourly means occurred at 14:00 on
weekdays (292.92) and noon on weekends (298.80).

![Observed five-minute counts averaged within Pacific clock hours. Weekday flow rises earlier and weekend flow peaks around noon.](rq5-flow.png)

Each non-null station reading has equal weight, including recorded zeros.
Hours start at the tick shown in Pacific time. Monday through Friday includes
holidays. These averages describe counts at individual detectors. Summing
them along the road could count the same vehicle multiple times.

## Missing readings and zeros

Of 769,692 expected station intervals, 156 were missing (0.0203%). Each
gap was a single five-minute interval. The spring clock jump contributes
no missing UTC intervals. There were also 5,421 suspect zeros, including
415 in succession at 401957 (34 h 35 min). A sustained zero count could
indicate a detector outage or a road closure. The file alone cannot
distinguish the cause. These runs may depress training means and make
persistence look unusually accurate within a run. Keep them flagged and
check errors separately as specified in the [protocol](ML_PROTOCOL.md#92-rq5--sr-87-northbound-flow-tt-041-ta-34).

In January–August alone, stations 404453, 404452 and 401957 accounted
for 4,965 of 5,421 zeros (91.6%). Of 584 zero runs, 503 lasted less than
an hour. The remaining 81 contained 3,799 zeros (70.1%). We chose 12 slots
because one hour spans the longest forecast horizon and isolates a small
share of runs containing most zero readings. This threshold measures how
much these runs affect scores. It cannot establish a detector failure.
No validation or test readings informed the choice.

Observed counts below use five-minute slots. Runs follow elapsed UTC time.

| Station | Missing | Longest gap | Zeros | Longest zero run |
|---|---:|---:|---:|---:|
| 401129 | 19 | 1 | 95 | 35 |
| 401957 | 16 | 1 | 1,032 | 415 |
| 404451 | 12 | 1 | 6 | 1 |
| 400178 | 12 | 1 | 128 | 35 |
| 401567 | 19 | 1 | 6 | 1 |
| 404452 | 12 | 1 | 1,929 | 253 |
| 401597 | 17 | 1 | 6 | 1 |
| 400418 | 9 | 1 | 105 | 35 |
| 400654 | 11 | 1 | 104 | 35 |
| 400664 | 13 | 1 | 6 | 1 |
| 404453 | 16 | 1 | 2,004 | 263 |

## Reproduce

Use the [TT-040 instructions](../../ingestion/sensors/README.md) to create
the external LargeST Parquet file. With the same `TT_DATA_DIR` set, run
`python -m ml.forecast_flow.eda` from the repository root. It filters by
the manifest's training bounds, verifies the grid, prints the aggregates
and regenerates the figure. No model fitting or scoring is involved.

Derived from [LargeST v1](../../data/manifests/largest.md), Xu Liu et al.,
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
