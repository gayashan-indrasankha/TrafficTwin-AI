# TT-024 · Six-node surrogate selection

**Simulated validation only.** RQ1 §9.1, protocol 7a92834. The v2 input is
from PR #46 at f7aeb72. Recheck its checksum against the merged dataset before
accepting these results. Holdout rows contribute input keys to coverage checks
only. Test evaluation, paired intervals and warm timing belong to TT-025.

## Reproduce

Use the pinned project environment and a fresh output directory. Supply the
root of the v2 checkout until its dataset lands on main. Keep the exact v1
runs.csv in six-node-benchmark-v1 under the external data directory.

```sh
python -m ml.surrogate.train --data "$TT_DATA_DIR" --v2-repo ../TrafficTwin-AI-23 --output "$TT_DATA_DIR/tt024-validation"
```

The command refuses to replace an existing output directory. Under each
version, reports/ contains selection and TT-012 evaluation JSON. Only JSON is
copied into artifacts/surrogate. Keep the original training fits outside Git.
Use only trusted local binaries with verified checksums and matching library
versions. Do not load pickles from other sources.

## Selection rules

Fit separately for each target, network version and configuration. V1 uses
demand in vehicles/hour and an AB closure flag. V2 adds detour limit in km/h
and truck fraction. Closure is 0 for open, 1 for closed. Apply training_bounds
in the selection manifest to the matching six-node configuration only.
V2 high demand is extrapolation outside the supported domain. No real-road
or OSM use. Completion was constant at 1.0 in training, so it has no model.

Use 160 training and 40 validation runs for v1, 600 and 200 for v2. Each
eligible finite target uses the same rows for all trials. The manifest records
counts per closure. No fitted statistics use validation data. Select baseline
and regressor separately by lowest overall validation MAE, retaining the first
tie in the displayed order. No refitting. A negative gain favours the baseline.

Piecewise interpolates demand means within each closure, clamping at endpoints.
Nearest uses distinct training points for scaling and the lowest demand for
ties. Linear adds demand × closure. RF names give trees and minimum leaf size,
with random state 17. Scikit-learn uses the BSD-3-Clause licence.

## v1 · Simulated validation MAE

| Trial | Speed (km/h) | Delay (s) | Journey (s) |
|---|---:|---:|---:|
| global_mean | 7.5326 | 34.2663 | 76.2151 |
| closure_mean | 1.9245 | 22.1801 | 22.1654 |
| piecewise | 0.8604 | 7.2249 | 7.5939 |
| linear | 0.8815 | 11.2095 | 11.4760 |
| rf_100_1 | 0.9649 | 7.7995 | 7.8854 |
| rf_100_5 | 0.9791 | 7.9564 | 8.0214 |
| rf_300_1 | 0.9653 | 7.8223 | 7.8790 |
| rf_300_5 | 0.9790 | 7.9635 | 8.0099 |
| Baseline | piecewise | piecewise | piecewise |
| Regressor | linear | rf_100_1 | rf_300_1 |
| Gain | -0.0211 | -0.5745 | -0.2851 |

## v2 · Simulated validation MAE

| Trial | Speed (km/h) | Delay (s) | Journey (s) |
|---|---:|---:|---:|
| global_mean | 7.6010 | 35.5569 | 82.6322 |
| closure_mean | 2.7731 | 22.5001 | 27.3399 |
| piecewise | 2.2979 | 9.4245 | 22.7649 |
| nearest | 1.3439 | 9.2294 | 13.2315 |
| linear | 2.1635 | 12.4625 | 24.9377 |
| rf_100_1 | 0.8512 | 7.2145 | 9.2032 |
| rf_100_5 | 0.8797 | 7.0730 | 8.8797 |
| rf_300_1 | 0.8385 | 7.1869 | 8.7866 |
| rf_300_5 | 0.8587 | 7.1748 | 8.6375 |
| Baseline | nearest | nearest | nearest |
| Regressor | rf_300_1 | rf_100_5 | rf_300_5 |
| Gain | +0.5054 | +2.1564 | +4.5939 |

Piecewise wins all three v1 comparisons. The selected forests beat nearest on all three v2 validation targets. The two validation designs differ, so these are within-version comparisons. See the evaluation JSON files for RMSE, R² and both closure groups.
