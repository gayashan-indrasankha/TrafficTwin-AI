# RQ5 training plan · TT-042 · 28 December 2026

Fixed before tuning under ML_PROTOCOL §9.2. Use the TT-041 split, eligibility
and pooled MAE, RMSE, then forest tie-break. Within a family break remaining
ties by listed order. Retain the training-only fit. Seed 42 throughout.
Python 3.11, scikit-learn 1.9.1, NumPy 2.4.6, PyArrow 21.0.0.

Fit one direct regressor per horizon across all 11 stations. Reuse TT-032
lags 0, 1, 2, 3, 6, 12 and strict previous 3, 6, 12 means. Add south-to-north
station index, target Pacific five-minute slot, day of week and weekend flag.
No future readings, scaling, filling, early stopping or target-derived inputs.
Require complete history within training for fitting. In replay allow observed
history from before the boundary. Never let a forecast target cross a boundary.

Four candidates per horizon, 12 fits total. Forests average noisy trees and
histogram boosting learns nonlinear corrections at a manageable CPU cost.

- RandomForestRegressor, 24 trees, bootstrap fraction 0.18 per tree, minimum
  leaf 10, max features 0.8, depths 12 and 18.
- HistGradientBoostingRegressor, 120 iterations, learning rate 0.1, L2 1,
  minimum leaf 30, 31 and 63 leaves. Both families use squared error.

Freeze selected file hashes, configuration, baseline IDs and commit before
the single test replay. Compare with all TT-041 baselines on common rows.
Use paired circular seven-day block bootstrap (2,000 draws, seed 42)
of pooled MAE differences across local calendar dates, retaining all
stations together. Report 2.5th and 97.5th percentiles as exploratory.
Inspect all stations including 401129 and 401957, day types, zero targets,
signed bias and large errors. No retuning after test.
