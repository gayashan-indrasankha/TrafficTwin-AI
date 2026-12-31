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
Review the two lane mismatches before fitting.

Run `python -m simulation.calibration.check` or set TT_SR87_TEST_DATA to
the external data root and run `python -m pytest -q tests/test_calibration_hour.py`.

## Simulated checks on SR-87, seed 17

| Base veh/h | Multiplier | Bypass share | 401129 | 404452 | 404453 |
|---|---|---|---|---|---|
| 600 | 1 | 0 | 599 | 586 | 569 |
| 600 | 1.5 | 0 | 899 | 876 | 854 |
| 600 | 1 | 0.10 | 600 | 527 | 564 |
| 3000 | 1 | 0.05 | 2995 | 2780 | 2768 |

All 11 detectors increased with the multiplier. All four trip results were
partial at the hour boundary. These are response checks only. TT-043 owns
synthetic recovery, real observations, parameter selection and evaluation.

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
