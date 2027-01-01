# 13. Results together

Gayashan read it. All members checked it and agreed on 1 January 2027 (reported by Gayashan).

## Overview

The table shows the MAE of each final model and of its best baseline on held-out test data. Lower is better. The last column compares
the two errors in one row. **Do not compare rows of different experiments**, because they have other units, places and tasks.
For RQ5, the baseline in each row was chosen on the validation data, before the test.

| Exp. | Case | Unit | Model MAE | Best baseline MAE | Model error compared with baseline |
|---|---|---|---:|---|---|
| RQ1 | v1, speed | km/h | 0.923 | 0.911 piecewise | **1% higher** |
| RQ1 | v1, delay | s | 12.034 | 9.774 piecewise | **23% higher** |
| RQ1 | v1, journey time | s | 12.359 | 9.881 piecewise | **25% higher** |
| RQ1 | v2 in range, speed | km/h | 1.003 | 1.459 nearest | 31% lower |
| RQ1 | v2 in range, delay | s | 6.564 | 9.863 piecewise | 33% lower |
| RQ1 | v2 in range, journey time | s | 10.196 | 15.406 nearest | 34% lower |
| RQ1 | v2 high demand, speed | km/h | 1.518 | 1.883 nearest | 19% lower |
| RQ1 | v2 high demand, delay | s | 40.912 | 42.372 piecewise | 3% lower |
| RQ1 | v2 high demand, journey time | s | 47.660 | 56.263 nearest | 15% lower |
| RQ2 | 70/15/15, 15 min | km/h | 2.027 | 2.313 persistence | 12% lower |
| RQ2 | 70/15/15, 30 min | km/h | 2.716 | 3.289 persistence | 17% lower |
| RQ2 | 70/15/15, 60 min | km/h | 3.371 | 3.842 last week | 12% lower |
| RQ2 | 70/10/20, 15 min | km/h | 2.021 | 2.317 persistence | 13% lower |
| RQ2 | 70/10/20, 30 min | km/h | 2.704 | 3.278 persistence | 18% lower |
| RQ2 | 70/10/20, 60 min | km/h | 3.348 | 3.950 last week | 15% lower |
| RQ3 | By type | vehicles per 15 s and direction | 1.75 | 7.31 default Nano | 76% lower |
| RQ3 | All vehicles together | vehicles per 15 s and direction | 0.88 | 0.88 tuned Small | **equal** |
| RQ4 | Ten fitting stations | vehicles per hour and station | 635.99 | 860.95 | 26% lower |
| RQ4 | Station 400654, never used for fitting | vehicles per hour and station | 615.10 | 698.00 | 12% lower |
| RQ4 | Two stations with a lane mismatch | vehicles per hour and station | 1161.13 | 807.55 | **44% higher** |
| RQ5 | 15 min | vehicles per 5 min | 17.04 | 23.13 persistence | 26% lower |
| RQ5 | 30 min | vehicles per 5 min | 18.76 | 27.44 persistence | 32% lower |
| RQ5 | 60 min | vehicles per 5 min | 21.00 | 35.36 weekday or weekend mean | 41% lower |
| RQ6 | All test trips | s | 210.112 | 239.880 median by distance | 12% lower |

Labels: RQ1 `ml_estimate` against `simulated`; RQ2 `forecast_replay`; RQ3 `ml_estimate` against `observed`; RQ4 `simulated` against `observed`; RQ5 `forecast_replay`; RQ6 `ml_estimate` against `observed`. For RQ4, "model" means the calibrated simulation and "baseline" the
simulation before calibration. The result files are linked in sections 7 to 12.

![Model error as a share of the best baseline error](figures/results-overview.png)

_Model error as a share of the best baseline error. Below 100% the model is better. Each row compares two errors of the same test, so do not rank the experiments with this figure. The two stations with a lane mismatch are also part of the ten fitting stations_

## What the results mean

**The trained models were better in both forecasting tasks.** In RQ2 and RQ5, the models were better than
the best baseline at every horizon. In RQ5 the advantage grew with the horizon. In RQ2 it was largest at 30 minutes.

**A simple method can win.** In RQ1 v1, interpolation was better than the trained model for all three targets. This version has only
demand and an open or closed road as inputs, so a simple line between known points is hard to beat. With more inputs in v2, the models
were better inside the trained range.

**An average can hide the hard cases.** The same pattern appears in several experiments:

- In RQ1, the model shows the effect of a closure at high demand on journey time about 75 s too small.
- In RQ2, the error 60 minutes ahead is 11.22 km/h in the morning peak and 2.27 km/h outside it (70/15/15 split).
- In RQ6, trips of 5 km or more have an MAE of 337.97 s, compared with 210.112 s for all trips.

These are often the cases that a planner needs most. So the models can support a decision, but they should not make it alone.

**Our own data helped more than new settings.** In RQ3, the pretrained detector did not know three-wheelers. Training on our own frames cut
the error by type from 7.31 to 1.75. Changing only the settings already gave the same total count error of 0.88. The trained model is better
at naming the vehicles, and not at finding more of them.

**Calibration made the simulation better, but not good.** In RQ4, the error fell by 26.1% for the ten stations. The mean GEH is still
11.07. The FHWA guide [15] gives an example target of GEH below 5 for more than 85% of road links. This target is for single
links, so our mean cannot show if we meet it. But an error of about 636 vehicles per hour and station is still large, so the simulation is not
ready for real decisions.

## Answers to the research questions

| No. | Short answer |
|---|---|
| RQ1 | Partly. Yes inside the trained range of v2. No on v1. At high demand the gain is small for delay and not certain for speed. The model is faster than SUMO |
| RQ2 | Better than both baselines at 15, 30 and 60 minutes, but with large errors in the morning peak |
| RQ3 | Training on our own frames made counting by type much better, but not the total. This is shown only for a later part of the same clip |
| RQ4 | Yes, the average error became smaller, but it is still large, and two stations became worse |
| RQ5 | Better than all baselines at every horizon on two months of recorded data |
| RQ6 | Better than all baselines on average, but weak for long trips. R² is only 0.190 |
