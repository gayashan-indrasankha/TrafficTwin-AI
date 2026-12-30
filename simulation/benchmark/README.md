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
