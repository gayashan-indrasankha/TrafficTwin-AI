# TT-028 · SR-87 hourly runner for TT-043

First prepare the [TT-026 network](../osm/README.md). Keep a local copy
of the exact network.net.xml under TT_DATA_DIR/sr87. Only the simulation
outputs are written to the caller's external output_root. The input can be
read-only. Use the project's Python 3.11 environment with SUMO 1.29.0.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.app.settings import Settings
from simulation.calibration.hour import simulate_hour

with TemporaryDirectory() as work:
    hour = simulate_hour(data=Settings().data_dir, output_root=Path(work),
                         base_vph=600, multiplier=1.5, route_split=0, seed=17)
    print(hour["counts"]["404452"], hour["result"]["run_id"])
```

Each call is one independent hour. Record the hour key, inputs, seed,
per-station counts and result before releasing the temporary folder.
Use a persistent output root to keep raw evidence (about 11 MB or more
per run). The caller must associate the local observation hour with the run.
The returned label is simulated, interval_s is 3600, counts keys are strings.
The nested result is a SimulationResult. Demand is rounded once and the
rounded bypass share is subtracted from the total. Full-hour injection
means vehicles can still be driving at 3600 s. A partial trip result can
still contain complete detector intervals. Do not substitute arrivals for
detector counts. Invalid, duplicate or missing intervals fail the run.

Rebuild the proposed mapping with the external ca_meta.csv by running
`python -m simulation.calibration.mapping`. Compare with stations.json.
Only derived edge positions and lane checks are stored. Metadata source:
[Xu Liu et al., LargeST](../../data/manifests/largest.md), 2019 California
metadata, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Use OSM attribution from TT-026. Map lanes include all imported lanes.
See [§9.3](../../docs/research/ML_PROTOCOL.md#93-rq4--sr-87-hourly-calibration-tt-028-ta-43) for the two lane mismatches and coverage rules.

Run `python -m simulation.calibration.check` or set TT_SR87_TEST_DATA to
the external data root and run `python -m pytest -q tests/test_calibration_hour.py`.

## Simulated checks on SR-87, seed 17

| Base veh/h | Multiplier | Bypass share | 401129 | 404452 | 404453 |
|---|---|---|---|---|---|
| 600 | 1 | 0 | 599 | 586 | 569 |
| 600 | 1.5 | 0 | 899 | 876 | 854 |
| 600 | 1 | 0.10 | 600 | 527 | 564 |
| 3000 | 1 | 0.05 | 2996 | 2780 | 2780 |

The 10% low-demand smoke case is outside the 5% fitting cap.
All 11 detectors increased with the multiplier. All four trip results were
partial at the hour boundary. These are response checks only. TT-043 owns
synthetic recovery, real observations, parameter selection and evaluation.

## TT-043 pre-fit grid · simulated

Run `python -m simulation.calibration.grid` with TT_DATA_DIR pointing to
the prepared SR-87 data root. Preserve the resulting `tt028-grid.jsonl`
outside Git. The command refuses to overwrite it. The file records each
seed separately, including station counts, last-step lane queues and failures.
Use a new output path via check_grid for a separate diagnostic run.

With SUMO 1.29.0 and sr87-n-v1, **45/45 runs passed**, with zero failures,
teleports, loading mismatches or vehicles waiting to enter at the end.
All runs returned 11 detector totals for [0, 3600). Unfinished vehicles
inside the network are expected, so the trip status is partial.
These checks used no observed flows and did not fit or evaluate TT-043.

Base 3000 veh/h, multipliers 0.5, 0.75, 1, 1.25, 1.5. Each row gives
the range across seeds 17, 18 and 19 with no warm-up. Queue is the
longest SUMO lane queue at t=3599 in metres for each run. Bypass arrivals
count only trips that finished before the horizon.

| Requested | Bypass | 404453 count | Unfinished | Bypass arrivals | Queue (m) |
|---:|---:|---:|---:|---:|---:|
| 1500 | 0% | 1418–1421 | 81–84 | 0 | 0 |
| 1500 | 2.5% | 1413–1418 | 84–87 | 33 | 0 |
| 1500 | 5% | 1410–1414 | 88–90 | 64 | 5.93–6.0 |
| 2250 | 0% | 2124–2128 | 124–127 | 0 | 0 |
| 2250 | 2.5% | 2119–2125 | 128–133 | 48–49 | 0 |
| 2250 | 5% | 2105–2108 | 143–148 | 84–90 | 6.0–79.95 |
| 3000 | 0% | 2827–2835 | 167–177 | 0 | 0 |
| 3000 | 2.5% | 2819–2826 | 175–184 | 65 | 0–13.5 |
| 3000 | 5% | 2780–2781 | 223–224 | 86–92 | 119.63 |
| 3750 | 0% | 3521–3533 | 223–234 | 0 | 0 |
| 3750 | 2.5% | 3520–3526 | 230–233 | 78–80 | 6.0–13.51 |
| 3750 | 5% | 3438–3451 | 307–317 | 80–90 | 195.74–203.07 |
| 4500 | 0% | 4219–4241 | 265–288 | 0 | 0 |
| 4500 | 2.5% | 4197–4218 | 290–310 | 83–87 | 6.03–79.95 |
| 4500 | 5% | 4091–4112 | 395–418 | 85–91 | 480.15–480.69 |

Without bypass, 404453 counts were 5.27–6.24% below demand.
Empty starts can therefore bias fitted demand upward. Queues and unfinished
trips remain possible with no teleports. A single final snapshot cannot
exclude earlier congestion.

The old flow schedule loaded 3749 of 3750 vehicles at seed 17 without
bypass. Its last request at 3599.04 s missed the last SUMO step.
Each route now schedules vehicle i of N at floor(i × 3600 / N), starting
at i = 0. Requests on the same step retain through-before-bypass order.
Rebuild any cached hours from the old schedule before comparing settings.

## Slow detours on the imported network

For the two slow TT-026 closures, the suspected one-lane edges 861058114 and
164419310 each accumulated **0 vehicle-seconds of stopped waiting** in both
runs. Their outgoing turns are priority-controlled, without a traffic light.
The largest waiting totals occurred elsewhere.

| Closed edge | Arrived | Mean journey (s) | Edge with most waiting | Waiting (vehicle-seconds) |
|---|---:|---:|---|---:|
| 28379297 | 75/75 | 1271.27 | 32837527 | 18663.33 |
| 28433666#1 | 75/75 | 1162.33 | 164419312#0 | 28898.00 |

These are simulated diagnostic runs on sr87-n-v1, separate from calibration.
To reproduce, use the TT-026 smoke scenario for each closed edge (300 veh/h,
900 s injection, 3600 s horizon, seed 42, SUMO 1.29.0). Use corridor.prepare
in a temporary directory, then add an additional file with
`<additional><edgeData id="wait" file="wait.xml" excludeEmpty="true"/></additional>`
to the runner's SUMO command. Compare edge waitingTime over the full interval
and average the arrived trip durations from tripinfo.xml.

Waiting on an approach can reflect downstream spillback. Edge 164419312#0
feeds a signalised junction. Check its phases and queue propagation before
changing route shares. Zero stopped waiting does not rule out slow movement.
These observations from one demand and seed cannot identify a real-world
bottleneck or justify changing the imported network.
