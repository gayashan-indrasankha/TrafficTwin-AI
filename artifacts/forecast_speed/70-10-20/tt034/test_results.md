# RQ2 test — 70-10-20

Label: `forecast_replay`. MAE/RMSE in km/h; R2 dimensionless. Fixed models and identical pairs.

## Primary: all eleven sensors

| Horizon (min) | Method | N pairs | MAE (km/h) | RMSE (km/h) | R2 |
|---|---|---:|---:|---:|---:|
| 15 | persistence | 114488 | 2.317070 | 5.804560 | 0.859531 |
| 15 | seasonal_week_utc | 114488 | 3.949685 | 11.042029 | 0.491677 |
| 15 | rf | 114488 | 2.021396 | 4.844234 | 0.902165 |
| 15 | gbm | 114488 | 2.044461 | 4.842114 | 0.902251 |
| 30 | persistence | 114488 | 3.278135 | 8.638913 | 0.688855 |
| 30 | seasonal_week_utc | 114488 | 3.949778 | 11.042046 | 0.491672 |
| 30 | rf | 114488 | 2.704026 | 6.615153 | 0.817558 |
| 30 | gbm | 114488 | 2.775418 | 6.701444 | 0.812767 |
| 60 | persistence | 114488 | 4.728030 | 12.075834 | 0.392025 |
| 60 | seasonal_week_utc | 114488 | 3.950004 | 11.042087 | 0.491660 |
| 60 | rf | 114488 | 3.347630 | 7.860966 | 0.742366 |
| 60 | gbm | 114488 | 3.445277 | 7.967484 | 0.735336 |

## Fixed sensitivity: scoring without sensor 404452

| Horizon (min) | Method | N pairs | MAE (km/h) | RMSE (km/h) | R2 |
|---|---|---:|---:|---:|---:|
| 15 | persistence | 104080 | 2.486854 | 6.077920 | 0.855636 |
| 15 | seasonal_week_utc | 104080 | 4.344654 | 11.580977 | 0.475870 |
| 15 | rf | 104080 | 2.165202 | 5.072280 | 0.899456 |
| 15 | gbm | 104080 | 2.185772 | 5.068825 | 0.899593 |
| 30 | persistence | 104080 | 3.507829 | 9.044040 | 0.680349 |
| 30 | seasonal_week_utc | 104080 | 4.344756 | 11.580996 | 0.475865 |
| 30 | rf | 104080 | 2.890226 | 6.925368 | 0.812571 |
| 30 | gbm | 104080 | 2.953781 | 7.010094 | 0.807957 |
| 60 | persistence | 104080 | 5.040984 | 12.634731 | 0.376133 |
| 60 | seasonal_week_utc | 104080 | 4.345005 | 11.581038 | 0.475851 |
| 60 | rf | 104080 | 3.567897 | 8.225150 | 0.735609 |
| 60 | gbm | 104080 | 3.640451 | 8.320880 | 0.729418 |

All per-sensor, peak/off-peak and near/not-near metrics and pair counts are in `test_results.json`.
No test-based ranking, retuning or new cohort exclusions. Baseline wins are retained.
