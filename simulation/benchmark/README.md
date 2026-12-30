# TT-022 six-node benchmark v1

The split in [v1_split.json](v1_split.json) follows [RQ1 §9.1](../../docs/research/ML_PROTOCOL.md)
at approved commit `7a92834`. The generator copies that file to the data directory
before launching SUMO. The six-node adapter and runner come from main at
`d03d7f7`. No December pilot rows are imported.

## Reproduce

Use the project's Python 3.11 development environment and set TT_DATA_DIR
to a writable directory outside the repository. Use a fresh directory for
each repeat. The generator refuses to overwrite an existing benchmark.

```sh
.venv/bin/python -m pip install eclipse-sumo==1.29.0 sumo-data==1.29.0
.venv/bin/python -m pytest -q tests/test_benchmark_v1.py tests/test_simulation_runner.py
.venv/bin/python -m simulation.benchmark.v1
```

Under TT_DATA_DIR/six-node-benchmark-v1, runs.csv has one simulated row per
(demand_vph, ab_closed, seed). The scenario column contains ScenarioSpec JSON.
Use runs/<run_id>/ for the original inputs, SUMO XML, logs and result.json.
Only a finished export with a validated manifest.json should be used downstream.
Copy the small manifest to data/manifests/six_node_benchmark_v1.json for a
reviewed release. Keep CSV and raw outputs outside Git. The SHA-256 covers
the exact CSV. Run IDs and runtime vary, so compare repeat runs by key and
traffic metrics rather than by file checksum.

## Follow one run

1. In v1.py, start with 300 veh/h, AB open and seed 1. In runner.py,
   run_scenario validates the scenario before creating a private work directory.
2. In six_node.py, prepare builds the network and requests a Poisson flow
   for 900 seconds. The nominal count is 300 × 900 / 3600 = 75. The realised
   number loaded can differ. SUMO runs until 1800 seconds to allow arrivals.
3. In metrics.py, read_metrics counts unfinished vehicles separately.
   Completion is arrived / loaded. Speed is the average of each arrival's
   3.6 × metres / seconds. Total delay includes both entry wait and time loss.
   Journey time includes entry wait and trip duration. Nulls stay empty in CSV.
4. Compare the paired closed run. Removing AB forces the AC–CD–DB detour.
   A teleport or any arrival bypassing the detour under closure fails the run.
   Unfinished trips alone make a run partial. A simulator failure stops the export.
5. The 240 rows cover 24 scenarios, with ten seeds each. Keep both closure
   states and every seed for each demand in one split. Train has 160 rows,
   validation 40 and test 40. The held-out demands only test interpolation.
   Never use seed, run ID, runtime or outcome counters as predictors.

## TT-023 · Six-node v2 (simulated)

See the [truck comparison and freeze decision](TRUCK_PILOT.md). The
[split manifest](results/split.json) records protocol 7a92834, configuration
source hashes and all points before the batch. The generator used for the
published data is 0355d88. The subsequent Ruff edit replaces dict constructors
with literals. Use LF source files to compare file hashes.

With Python 3.11, SUMO 1.29.0 and TT_DATA_DIR set outside Git, run from
the repository root using fresh output directories.

```sh
python -m simulation.benchmark.truck_pilot
python -m simulation.benchmark.v2
python -m simulation.benchmark.report_v2
```

The exploratory pilot uses tt023-truck-pilot. The other commands write to
six-node-benchmark-v2. Generation refuses an existing directory. The report
checks every raw result against its planned inputs and CSV record, including
arrival counts by vehicle type, paired loads and closed-road detours.
Raw XML, simulator logs and the detailed runs.csv stay outside Git.

The [derived dataset](results/benchmark_v2.csv) has one row per simulation.
The [dataset manifest](../../data/manifests/six_node_benchmark_v2.json)
checksums the published CSV (UTF-8, LF). Run IDs and runtimes change on
regeneration. Compare factors and outcomes by point, closure and seed.
For TT-024 use only demand_vph, detour_speed_kmh, heavy_vehicle_share and
ab_closed as inputs. Never train with realised counts, identifiers or seeds.

Each of 120 midpoint Latin hypercube points has both closures and seeds 1–5.
All 1,200 runs completed without teleports. All 600 pairs matched on loaded
count. Training completion is constant at 1.0, so omit the completion model.
Completion was 1.0 throughout. No models were trained or scored.

### Simulated seed noise

| Split | Runs | Speed (km/h) | Total delay (s) | Journey (s) | Completion |
|---|---:|---:|---:|---:|---:|
| Train | 600 | 0.9345 | 12.0207 | 12.0120 | 0 |
| Validation | 200 | 0.7844 | 12.1323 | 12.0899 | 0 |
| In-range test | 200 | 0.8013 | 11.6134 | 11.4794 | 0 |
| High-demand test | 200 | 0.5653 | 20.1839 | 20.6594 | 0 |

[Full results by closure](results/noise.json) include coverage. For each
target, group by point and closure within each split. Take the square root
of the seed-count-weighted mean of sample variances. All groups have five
eligible seeds and no rows were excluded. This is a noise reference, not a
guaranteed error bound. Report high demand separately as extrapolation.
Speed limit and truck share correlate in the two test partitions (about
−0.47 in-range and +0.50 high-demand), limiting interpretation of individual
effects. This synthetic network does not represent observed Colombo traffic.

![Simulated training runs by demand and closure](results/training.png)
