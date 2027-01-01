# RQ1 · Predicting six-node SUMO outcomes

Lasal · TT-025 · 31 December 2026

**Use the piecewise baseline for v1.** Its mean absolute error was lower on all three targets.
On v2 the random forests beat the nearest training point on average for each target in both splits.
At high demand the speed interval crosses zero and the forests underestimate the mean journey
time increase from closing AB by about 75 seconds. Use SUMO to investigate high-load closures.

## Scope and method

The inputs are demand in vehicles/hour and AB closure. v2 adds detour speed and truck share.
Outputs estimate mean speed, total delay and journey time for arrivals on a simulated network.
These results cannot establish accuracy on real roads, OSM corridors or live traffic.
The truck and speed settings are correlated, so the benchmark cannot isolate their effects.

We used training fits selected by validation MAE without refitting. RF IDs give tree count and minimum
leaf size. Linear regression includes a demand × closure interaction. The v1 comparator interpolates
training means by demand within closure state. v2 uses the closest standardised training point with
matching closure. Each test partition was scored once after [freezing the method](https://github.com/gayashan-indrasankha/TrafficTwin-AI/commit/b0ac081).

All 440 runs completed, with 100% completion in both groups and no excluded rows.
Gain is baseline MAE minus model MAE. Intervals use 1,000 paired whole-point bootstrap draws
(seed 17), keeping all seeds and closure states together. v1 has only two test levels, so
its intervals have limited precision. Noise is the square root of the seed-count-weighted mean
sample variance within scenario. All groups qualified. RMSE/noise compares the same rows.
Noise is a reference and can exceed model RMSE. R² and ratios are unitless.


## v1 · held-out demand

| Target | AB | n | MAE | RMSE | R² | Baseline MAE | Gain [95% interval] | Noise | RMSE/noise |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed (km/h) linear | overall | 40 | 0.923 | 1.217 | 0.978 | 0.911 | -0.011 [-0.019, -0.004] | 1.270 | 0.96 |
| Speed (km/h) linear | open | 20 | 0.655 | 0.780 | 0.696 | 0.648 | -0.007 [-0.014, 0.000] | 0.810 | 0.96 |
| Speed (km/h) linear | closed | 20 | 1.190 | 1.534 | 0.727 | 1.174 | -0.016 [-0.037, 0.006] | 1.603 | 0.96 |
| Delay (s) rf_100_1 | overall | 40 | 12.034 | 22.732 | 0.724 | 9.774 | -2.260 [-4.040, -0.479] | 17.187 | 1.32 |
| Delay (s) rf_100_1 | open | 20 | 2.254 | 2.729 | 0.644 | 1.668 | -0.585 [-0.925, -0.246] | 2.312 | 1.18 |
| Delay (s) rf_100_1 | closed | 20 | 21.813 | 32.031 | 0.320 | 17.879 | -3.934 [-7.156, -0.712] | 24.196 | 1.32 |
| Journey (s) rf_300_1 | overall | 40 | 12.359 | 23.264 | 0.928 | 9.881 | -2.479 [-4.439, -0.518] | 17.190 | 1.35 |
| Journey (s) rf_300_1 | open | 20 | 2.461 | 2.944 | 0.605 | 1.956 | -0.505 [-0.963, -0.047] | 2.606 | 1.13 |
| Journey (s) rf_300_1 | closed | 20 | 22.258 | 32.768 | 0.286 | 17.806 | -4.452 [-7.915, -0.990] | 24.170 | 1.36 |

Closed minus open at identical inputs and seed. No unmatched rows.

| Target | Pairs | SUMO mean change | ML mean change | Change MAE |
|---|---:|---:|---:|---:|
| Speed (km/h) | 20 | -15.60 | -15.87 | 1.04 |
| Delay (s) | 20 | 66.62 | 82.98 | 19.91 |
| Journey (s) | 20 | 164.90 | 182.03 | 20.32 |

![Estimates against simulation and residuals by demand for test](rq1_test.png)

## v2 · in range

| Target | AB | n | MAE | RMSE | R² | Baseline MAE | Gain [95% interval] | Noise | RMSE/noise |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed (km/h) rf_300_1 | overall | 200 | 1.003 | 1.326 | 0.972 | 1.459 | 0.456 [0.173, 0.738] | 0.801 | 1.65 |
| Speed (km/h) rf_300_1 | open | 100 | 0.575 | 0.669 | 0.811 | 0.661 | 0.086 [0.016, 0.192] | 0.689 | 0.97 |
| Speed (km/h) rf_300_1 | closed | 100 | 1.431 | 1.752 | 0.892 | 2.258 | 0.826 [0.278, 1.382] | 0.900 | 1.95 |
| Delay (s) rf_100_5 | overall | 200 | 6.564 | 11.649 | 0.944 | 11.220 | 4.656 [1.932, 7.545] | 11.613 | 1.00 |
| Delay (s) rf_100_5 | open | 100 | 2.104 | 2.397 | 0.803 | 2.333 | 0.229 [0.048, 0.454] | 2.489 | 0.96 |
| Delay (s) rf_100_5 | closed | 100 | 11.024 | 16.299 | 0.899 | 20.107 | 9.084 [3.735, 14.814] | 16.234 | 1.00 |
| Journey (s) rf_300_5 | overall | 200 | 10.196 | 19.733 | 0.950 | 15.406 | 5.209 [1.922, 8.825] | 11.479 | 1.72 |
| Journey (s) rf_300_5 | open | 100 | 2.015 | 2.359 | 0.813 | 2.369 | 0.355 [0.120, 0.650] | 2.447 | 0.96 |
| Journey (s) rf_300_5 | closed | 100 | 18.378 | 27.807 | 0.790 | 28.442 | 10.064 [3.643, 17.172] | 16.049 | 1.73 |

Closed minus open at identical inputs and seed. No unmatched rows.

| Target | Pairs | SUMO mean change | ML mean change | Change MAE |
|---|---:|---:|---:|---:|
| Speed (km/h) | 100 | -13.67 | -13.49 | 1.36 |
| Delay (s) | 100 | 66.17 | 63.13 | 9.49 |
| Journey (s) | 100 | 153.81 | 145.57 | 17.68 |

![Estimates against simulation and residuals by demand for v2_in_range](rq1_v2_in_range.png)

## v2 · high demand extrapolation

**With AB open** across the 100 high-demand runs, the piecewise baseline had lower MAE for delay
and journey time, while the random forest had lower MAE for [speed](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_speed_kmh_rf_300_1.json). For [delay](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_total_delay_s_rf_100_5.json),
MAE was 8.71 s for the baseline versus 10.05 s for the forest. For
[journey time](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_journey_time_s_rf_300_5.json),
it was 9.44 s versus 10.75 s. The table below uses the nearest training point as the
prespecified v2 baseline for all gains and intervals.

| Target | AB | n | MAE | RMSE | R² | Baseline MAE | Gain [95% interval] | Noise | RMSE/noise |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed (km/h) rf_300_1 | overall | 200 | 1.518 | 2.094 | 0.943 | 1.883 | 0.365 [-0.008, 0.869] | 0.565 | 3.70 |
| Speed (km/h) rf_300_1 | open | 100 | 1.046 | 1.591 | 0.159 | 1.287 | 0.241 [0.129, 0.367] | 0.701 | 2.27 |
| Speed (km/h) rf_300_1 | closed | 100 | 1.990 | 2.497 | 0.263 | 2.479 | 0.489 [-0.216, 1.421] | 0.384 | 6.50 |
| Delay (s) rf_100_5 | overall | 200 | 40.912 | 58.472 | 0.710 | 50.274 | 9.362 [4.379, 15.005] | 20.184 | 2.90 |
| Delay (s) rf_100_5 | open | 100 | 10.050 | 17.871 | -0.208 | 10.397 | 0.347 [-0.578, 1.233] | 8.982 | 1.99 |
| Delay (s) rf_100_5 | closed | 100 | 71.774 | 80.738 | -2.685 | 90.151 | 18.377 [9.075, 29.209] | 27.094 | 2.98 |
| Journey (s) rf_300_5 | overall | 200 | 47.660 | 69.240 | 0.794 | 56.263 | 8.603 [1.974, 17.602] | 20.659 | 3.35 |
| Journey (s) rf_300_5 | open | 100 | 10.746 | 20.514 | -0.152 | 11.141 | 0.396 [-0.490, 1.231] | 9.872 | 2.08 |
| Journey (s) rf_300_5 | closed | 100 | 84.575 | 95.748 | -1.521 | 101.385 | 16.810 [3.617, 34.844] | 27.498 | 3.48 |

Closed minus open at identical inputs and seed. No unmatched rows.

| Target | Pairs | SUMO mean change | ML mean change | Change MAE |
|---|---:|---:|---:|---:|
| Speed (km/h) | 100 | -16.83 | -15.72 | 1.76 |
| Delay (s) | 100 | 207.62 | 145.55 | 62.44 |
| Journey (s) | 100 | 291.87 | 217.05 | 75.35 |

![Estimates against simulation and residuals by demand for v2_high_demand](rq1_v2_high_demand.png)

## Error patterns and timing

Closure increases errors across all targets. At high demand journey MAE rises from 10.75 s
open to 84.57 s closed. The mean simulated change is 291.87 s versus 217.05 s predicted.
In-range delay RMSE is close to seed noise, but high-demand delay RMSE is 2.90 times noise.

Validation timings on Apple M2 running macOS 26.4 with SUMO 1.29.0.
For each scenario we timed one SUMO run and 30 in-memory three-target calls after five warm-ups.
Ratios divide median SUMO runtime by median inference time. SUMO includes process startup.
Model loading includes verification. Runner overhead is additional wall time outside SUMO.

| Set | Scenarios | Load (ms) | Median runner overhead (ms) | SUMO (ms) | Warm (ms) | Ratio |
|---|---:|---:|---:|---:|---:|---:|
| v1 | 40 | 8.18 | 530.18 | 299.67 | 14.30 | 20.96× |
| v2 | 200 | 25.09 | 534.23 | 299.53 | 24.90 | 12.03× |

A separate local TT-027 v1 API check (20 warm loopback requests at 600 vehicles/hour, seed 42,
AB open) took 49.3 ms median and 102.2 ms maximum including HTTP, below the 200 ms target
for that scenario only. Training time was unavailable from TT-024. No training was repeated.

## Evidence

- [Approved protocol](https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/7a92834/docs/research/ML_PROTOCOL.md) and [evaluation rules](ML_PROTOCOL.md)
- [v1 manifest](../../data/manifests/six_node_benchmark_v1.json) and [v2 manifest](../../data/manifests/six_node_benchmark_v2.json)
- [v1 selection](../../artifacts/surrogate/selection_v1.json) and [v2 selection](../../artifacts/surrogate/selection_v2.json)
- [Nine evaluation artifacts](../../artifacts/surrogate/), [summary](../../artifacts/surrogate/rq1_summary.json) and [timings](../../artifacts/surrogate/rq1_timing.json)

For audit, inspect the saved artifacts. To regenerate figures from cached predictions use
`python -m ml.surrogate.plots /path/to/tt025-final`. Preserve the run markers and frozen files.
