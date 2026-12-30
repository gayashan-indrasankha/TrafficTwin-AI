# TT-033 validation sensitivity: exclude scoring targets from sensor 404452

Label: `forecast_replay`. Frozen models/predictions; no retraining or reselection. The primary all-sensor tables remain unchanged.

Pair-weighted MAE/RMSE in km/h; R2 is not aggregated from per-sensor R2. Models were trained with all 11 sensors; this is a scoring sensitivity, not a clean-data retraining experiment.

| Scheme | Horizon (min) | Model/baseline | Sensors | Pairs | MAE (km/h) | RMSE (km/h) |
|---|---:|---|---:|---:|---:|---:|
| 70-10-20 | 15 | gbm_l31 | 10 | 52080 | 2.246913 | 5.004239 |
| 70-10-20 | 15 | persistence | 10 | 52080 | 2.715660 | 6.468145 |
| 70-10-20 | 15 | rf_d12 | 10 | 52080 | 2.232520 | 5.028055 |
| 70-10-20 | 15 | seasonal_week_utc | 10 | 52080 | 3.505848 | 9.269374 |
| 70-10-20 | 30 | gbm_l31 | 10 | 52080 | 3.154521 | 7.265945 |
| 70-10-20 | 30 | persistence | 10 | 52080 | 4.076337 | 10.240600 |
| 70-10-20 | 30 | rf_d12 | 10 | 52080 | 3.094978 | 7.249379 |
| 70-10-20 | 30 | seasonal_week_utc | 10 | 52080 | 3.505953 | 9.269414 |
| 70-10-20 | 60 | gbm_l31 | 10 | 52080 | 4.053730 | 9.048638 |
| 70-10-20 | 60 | persistence | 10 | 52080 | 6.289420 | 15.389757 |
| 70-10-20 | 60 | rf_d12 | 10 | 52080 | 4.002825 | 9.093793 |
| 70-10-20 | 60 | seasonal_week_utc | 10 | 52080 | 3.506055 | 9.269455 |
| 70-15-15 | 15 | gbm_l31 | 10 | 78140 | 2.216286 | 5.078088 |
| 70-15-15 | 15 | persistence | 10 | 78140 | 2.644176 | 6.416085 |
| 70-15-15 | 15 | rf_d12 | 10 | 78140 | 2.204381 | 5.106714 |
| 70-15-15 | 15 | seasonal_week_utc | 10 | 78140 | 3.904216 | 10.455875 |
| 70-15-15 | 30 | gbm_l31 | 10 | 78140 | 3.069390 | 7.215994 |
| 70-15-15 | 30 | persistence | 10 | 78140 | 3.876006 | 9.913458 |
| 70-15-15 | 30 | rf_d12 | 10 | 78140 | 3.014761 | 7.184053 |
| 70-15-15 | 30 | seasonal_week_utc | 10 | 78140 | 3.904286 | 10.455899 |
| 70-15-15 | 60 | gbm_l31 | 10 | 78140 | 3.883093 | 8.767230 |
| 70-15-15 | 60 | persistence | 10 | 78140 | 5.754393 | 14.341191 |
| 70-15-15 | 60 | rf_d12 | 10 | 78140 | 3.833484 | 8.768699 |
| 70-15-15 | 60 | seasonal_week_utc | 10 | 78140 | 3.904354 | 10.455923 |
