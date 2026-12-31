# RQ2 test — 70-15-15

Label: `forecast_replay`. MAE/RMSE in km/h; R2 dimensionless. Fixed models and identical pairs.

## Primary: all eleven sensors

| Horizon (min) | Method | N pairs | MAE (km/h) | RMSE (km/h) | R2 |
|---|---|---:|---:|---:|---:|
| 15 | persistence | 85822 | 2.313252 | 5.728905 | 0.871027 |
| 15 | seasonal_week_utc | 85822 | 3.841680 | 10.735577 | 0.547094 |
| 15 | rf | 85822 | 2.027138 | 4.783124 | 0.910096 |
| 15 | gbm | 85822 | 2.054398 | 4.792507 | 0.909743 |
| 30 | persistence | 85822 | 3.288798 | 8.581022 | 0.710640 |
| 30 | seasonal_week_utc | 85822 | 3.841804 | 10.735602 | 0.547088 |
| 30 | rf | 85822 | 2.716004 | 6.574856 | 0.830123 |
| 30 | gbm | 85822 | 2.793073 | 6.668251 | 0.825263 |
| 60 | persistence | 85822 | 4.837125 | 12.279055 | 0.407484 |
| 60 | seasonal_week_utc | 85822 | 3.842106 | 10.735657 | 0.547074 |
| 60 | rf | 85822 | 3.371323 | 7.906984 | 0.754307 |
| 60 | gbm | 85822 | 3.476900 | 8.013908 | 0.747618 |

## Fixed sensitivity: scoring without sensor 404452

| Horizon (min) | Method | N pairs | MAE (km/h) | RMSE (km/h) | R2 |
|---|---|---:|---:|---:|---:|
| 15 | persistence | 78020 | 2.482022 | 5.998135 | 0.867445 |
| 15 | seasonal_week_utc | 78020 | 4.225848 | 11.259568 | 0.532902 |
| 15 | rf | 78020 | 2.170899 | 5.007874 | 0.907600 |
| 15 | gbm | 78020 | 2.196024 | 5.016430 | 0.907284 |
| 30 | persistence | 78020 | 3.518576 | 8.982791 | 0.702702 |
| 30 | seasonal_week_utc | 78020 | 4.225984 | 11.259594 | 0.532895 |
| 30 | rf | 78020 | 2.902176 | 6.882658 | 0.825465 |
| 30 | gbm | 78020 | 2.971993 | 6.974663 | 0.820768 |
| 60 | persistence | 78020 | 5.159835 | 12.847973 | 0.391796 |
| 60 | seasonal_week_utc | 78020 | 4.226316 | 11.259652 | 0.532878 |
| 60 | rf | 78020 | 3.592225 | 8.273092 | 0.747817 |
| 60 | gbm | 78020 | 3.673308 | 8.368754 | 0.741951 |

All per-sensor, peak/off-peak and near/not-near metrics and pair counts are in `test_results.json`.
No test-based ranking, retuning or new cohort exclusions. Baseline wins are retained.
