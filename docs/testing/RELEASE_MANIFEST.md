# TT-097 · Release manifest and claims check

**For release v1.0.0, 2 January 2027.** Owner: Gayashan. First checked on `main` at `5b70b2a`, last checked at `b368f5d`. This version has the final
website design ([83](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/83)) and the CCTV page that detects vehicles while the clip plays ([82](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/82)).

This document lists what the product can do, which results we may claim, and where the evidence is. Section 5
lists the open points, and section 6 the review.

## 1. How this was checked

- **Features:** each requirement in the [PRD](../requirements/PRD.md) was compared with the code, the tests and the
  integration review TT-096 ([59](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/59)).
- **Numbers:** a script searched the saved result files for all 526 decimal numbers in the five model cards. 510 were
  found directly. The other 16 were recalculated from saved or listed values and are correct: 8 times in milliseconds,
  6 sums over vehicle types and 2 differences. The script does not check whole numbers or sentences.
- **Calibration:** the saved runs were used to repeat the selection of the settings and the synthetic test. The held-out errors
  were not recalculated, so that the held-out data is not used again.
- **Main results:** every row in section 3 was read from its result file, with the right split, horizon and unit.
- **Finished pages:** all nine pages were tested with the real files on Gayashan's laptop, also the speed forecast (TT-096, round 3).
- **Report and slides:** a script compared the 21 result rows in the report and the main numbers on the slides with the saved result files.
  All match. It does not check sentences. The slides are not in the repository.
- No model was trained or evaluated for this check, and no test set was used again.

| Status | Meaning |
|---|---|
| Verified | It is in `main`, works, and there is evidence |
| With limitations | It is in `main` and works, but something is missing or not checked |
| Not implemented | It is not in `main` |
| Blocked | It cannot continue until something else is finished |

## 2. Features

M = must, S = should, C = stretch.

| ID | Feature | Pri | Status | Evidence and what is missing | Owner |
|---|---|---|---|---|---|
| FR-SIM-1 | Run the six-node benchmark | M | Verified | Real SUMO runs in [TT-090](TT-090.md), TT-096 and the [review of 53](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/53#issuecomment-8264519209) | Lasal |
| FR-SIM-2 | ML estimate for a scenario | M | Verified | Tested with the real v1 models on 1 January 2027. Demand of 299 and 1401 vehicles per hour was refused. Speed: see NFR-5 | Lasal |
| FR-SIM-3 | Close a road on the SR-87 map | M | Verified | 7 roads can be closed. Real SUMO runs in the [review of 53](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/53#issuecomment-8264519209). The demand is synthetic. The simulator does not use the calibrated settings | Lasal |
| FR-SIM-4 | Compare open and closed | M | Verified | Same review, and [six-node.pw.ts](../../frontend/integration/six-node.pw.ts) | Lasal |
| FR-SIM-5 | Several or timed closures | C | Not implemented | Cut by the team on 31 December 2026 | Lasal |
| FR-FC-1 | Speed forecast 15, 30 and 60 minutes ahead | M | Verified | Real data and models of the 70/15/15 split: 44 of 44 forecasts in Docker are the same as our code. Times without complete history are refused (TT-096, [58](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/58)) | Yasith |
| FR-FC-2 | Flow forecast | M | Verified | Real models and data: 30 forecasts for station 400418 in December 2019 worked. A start time with missing history is refused ([68](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/68)) | Hesara |
| FR-SEN-1 | Sensor time series with gaps | M | Verified | Real SR-87 files. Missing values stay gaps and are never zero ([68](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/68), [test_sensor_replay.py](../../tests/test_sensor_replay.py)) | Hesara |
| FR-CAL-1 | Calibrated against uncalibrated simulation | M | Verified | The page shows the saved result with the fitted settings, both weeks, MAE, RMSE and GEH ([68](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/68), [report](../research/RQ4_CALIBRATION.md)) | Hesara |
| FR-CV-1 | Count vehicles in an approved clip | M | Verified | Real model runs on 1 and 2 January 2027 (TT-096). The page also counts while the clip plays: 109 vehicles, as in the saved run. Upload limits of 200 MB and 5 minutes in [test_video_api.py](../../tests/test_video_api.py) | Gayashan |
| FR-CV-2 | Counting accuracy against manual counts | M | Verified | [Result file](../../artifacts/cctv_counting/finetuned/evaluation_test.json), shown on the CCTV page | Gayashan |
| FR-GPS-1 | Taxi speeds on a map | M | Verified | Three recorded hours compared with the real Porto file (TT-096) | Pasindu |
| FR-GPS-2 | Travel time for a trip | S | Verified | Real model tested, unknown cells are refused (TT-096) | Pasindu |
| FR-PLT-1 | Dashboard with source, period and label | M | Verified | The two cards without details are fixed ([79](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/79)) and were tested again in Docker (TT-096) | Pasindu |
| FR-PLT-2 | Model Evaluation page | M | Verified | All 74 saved records of RQ1, RQ2, RQ3, RQ5 and RQ6 are shown with their baselines and limits ([67](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/67)). There are no predicted against actual plots, because no plot data was saved. RQ4 has its own page | Yasith |
| FR-PLT-3 | Dataset Explorer | M | With limitations | All 13 manifests are shown with source, licence, period and splits ([76](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/76)). The PRD also asks for sample rows. Only the synthetic dataset shows them | Yasith |
| FR-PLT-4 | Long jobs run in the background | M | Verified | SUMO and CCTV jobs in TT-096, [test_backend_jobs.py](../../tests/test_backend_jobs.py) | Gayashan |
| FR-PLT-5 | About and Reports page | S | Verified | All five model cards are linked, and the links to datasets and evaluations open finished pages. The calibration report is not linked there | Pasindu |

### Quality rules

| ID | Rule | Status | Evidence and what is missing | Owner |
|---|---|---|---|---|
| NFR-1 | Reproducibility | With limitations | `docker compose up` starts the app ([TT-094](TT-094.md), and CI on every change). Every dataset manifest has a source, licence, checksum and split. The saved model selections of RQ1 and RQ5 name no source or licence, these are only in the dataset manifests | All |
| NFR-2 | Honesty | With limitations | Sections 3 and 4. The numbers in the report and the slides match the saved results. Many human checks in the [AI log](../AI_USE.md) are still open | Gayashan |
| NFR-3 | Testing | Verified | CI passes on `main` at `b368f5d`. The browser tests of the main journeys are merged ([66](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/66), [record](TT-093.md)) | Pasindu |
| NFR-4 | Security | With limitations | [TT-094](TT-094.md). No `shell=True` in our Python code, and no video, model file or `.env` in Git. On 1 January 2027 Hesara ran Gitleaks 8.30.1 on `main` at `43e022e` and on the history of the remote branches, and it found no leaks. Hesara also checked all 545 tracked files and found no raw GPS data, private CCTV footage, model files or keys. Changes merged after `43e022e` are not covered, so the search must run once more on the final release commit. The website now passes on the "do not store" rule of the CCTV replay ([69](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/69)) | Hesara |
| NFR-5 | Performance | Verified | See the table below. All four actions are under their target on Gayashan's laptop. Other computers were not measured | Gayashan |
| NFR-6 | Licensing | With limitations | No AGPL found in 619 npm packages and the installed Python packages. `cuda-toolkit`, which comes only with the graphics card version of PyTorch, names no licence: TO CONFIRM | Gayashan |
| NFR-7 | Accessibility | With limitations | The final design was checked in the light and the dark theme: text contrast, keyboard use and the width of a 375 px screen ([record](ACCESSIBILITY.md)). The pale buttons and the pale chart label are fixed. This is not a full audit, and no screen reader was used | Pasindu |

Times measured on 2 January 2027 on Gayashan's laptop (Windows 11), through the website, in Docker with the final design:

| Action | Target | Measured |
|---|---:|---:|
| ML estimate, warm, 30 requests | under 200 ms | median 36 ms, slowest 50 ms |
| Page load, 9 pages with 3 loads each, without Docker | under 3 s | median 429 ms, slowest 1,394 ms |
| Flow forecast, 11 stations with 3 start times | under 1 s | median 254 ms, slowest 417 ms |
| Speed forecast, 11 sensors with 4 start times | under 1 s | median 310 ms, slowest 453 ms |

Page load was measured with an empty browser cache. It is the time until the browser's load event. Data that a page requests after that is not included.

## 3. Test results we may claim

MAE is the average size of the error, so lower is better. "Best baseline" is the simple method with the lowest test MAE. All
results are on held-out test data.

### RQ1 · Can ML replace a SUMO run? (Lasal)

The numbers are errors of `ml_estimate` against `simulated` values. The files carry the label `simulated`.

| Test | Target | Model MAE | Best baseline MAE | Better | Evidence |
|---|---|---:|---:|---|---|
| v1 | Speed (km/h) | 0.923 | 0.911 piecewise | **Baseline** | [file](../../artifacts/surrogate/evaluation_v1_test_mean_speed_kmh_linear.json) |
| v1 | Delay (s) | 12.034 | 9.774 piecewise | **Baseline** | [file](../../artifacts/surrogate/evaluation_v1_test_mean_total_delay_s_rf_100_1.json) |
| v1 | Journey time (s) | 12.359 | 9.881 piecewise | **Baseline** | [file](../../artifacts/surrogate/evaluation_v1_test_mean_journey_time_s_rf_300_1.json) |
| v2 in range | Speed (km/h) | 1.003 | 1.459 nearest | Model | [file](../../artifacts/surrogate/evaluation_v2_v2_in_range_mean_speed_kmh_rf_300_1.json) |
| v2 in range | Delay (s) | 6.564 | 9.863 piecewise | Model | [file](../../artifacts/surrogate/evaluation_v2_v2_in_range_mean_total_delay_s_rf_100_5.json) |
| v2 in range | Journey time (s) | 10.196 | 15.406 nearest | Model | [file](../../artifacts/surrogate/evaluation_v2_v2_in_range_mean_journey_time_s_rf_300_5.json) |
| v2 high demand | Speed (km/h) | 1.518 | 1.883 nearest | Model, not certain | [file](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_speed_kmh_rf_300_1.json) |
| v2 high demand | Delay (s) | 40.912 | 42.372 piecewise | Model, small gain | [file](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_total_delay_s_rf_100_5.json) |
| v2 high demand | Journey time (s) | 47.660 | 56.263 nearest | Model | [file](../../artifacts/surrogate/evaluation_v2_v2_high_demand_mean_journey_time_s_rf_300_5.json) |

For v2, the table in the model card compares only with the nearest training point. For delay, piecewise interpolation is the better
baseline, so this table uses it.

### RQ2 · Speed forecast (Yasith)

Label `forecast_replay`, random forest, km/h. The best baseline is persistence (15 and 30 minutes) or the same time last week (60 minutes).

| Split | Minutes ahead | Model MAE | Best baseline MAE | Better | Evidence |
|---|---:|---:|---:|---|---|
| 70/15/15 | 15 | 2.027 | 2.313 persistence | Model | [file](../../artifacts/forecast_speed/70-15-15/tt034/evaluation_rf_15min_test.json) |
| 70/15/15 | 30 | 2.716 | 3.289 persistence | Model | [file](../../artifacts/forecast_speed/70-15-15/tt034/evaluation_rf_30min_test.json) |
| 70/15/15 | 60 | 3.371 | 3.842 last week | Model | [file](../../artifacts/forecast_speed/70-15-15/tt034/evaluation_rf_60min_test.json) |
| 70/10/20 | 15 | 2.021 | 2.317 persistence | Model | [file](../../artifacts/forecast_speed/70-10-20/tt034/evaluation_rf_15min_test.json) |
| 70/10/20 | 30 | 2.704 | 3.278 persistence | Model | [file](../../artifacts/forecast_speed/70-10-20/tt034/evaluation_rf_30min_test.json) |
| 70/10/20 | 60 | 3.348 | 3.950 last week | Model | [file](../../artifacts/forecast_speed/70-10-20/tt034/evaluation_rf_60min_test.json) |

### RQ3 · Vehicle counting (Gayashan)

Label `ml_estimate`, compared with `observed` manual counts. Wrong vehicles per 15 seconds and direction.

| Measure | Fine-tuned Nano | Best pretrained version | Better | Evidence |
|---|---:|---:|---|---|
| MAE by type, sum of six types | 1.75 | 7.31 default Nano | Model | [file](../../artifacts/cctv_counting/finetuned/evaluation_test.json) |
| MAE, all vehicles together | 0.88 | 0.88 tuned Small | **Same** | [file](../../artifacts/cctv_counting/finetuned/evaluation_test.json) |

### RQ5 · Flow forecast (Hesara)

Label `forecast_replay`, vehicles per 5 minutes.

| Minutes ahead | Model MAE | Best baseline MAE | Better | Evidence |
|---:|---:|---:|---|---|
| 15 | 17.04 | 23.13 persistence | Model | [file](../../artifacts/forecast_flow/evaluation_test.json) |
| 30 | 18.76 | 27.44 persistence | Model | [file](../../artifacts/forecast_flow/evaluation_test.json) |
| 60 | 21.00 | 35.36 weekday or weekend mean | Model | [file](../../artifacts/forecast_flow/evaluation_test.json) |

### RQ6 · Taxi travel time (Pasindu)

Label `ml_estimate`, compared with `observed` trips.

| Measure | Model | Best baseline | Better | Evidence |
|---|---:|---:|---|---|
| MAE (s) | 210.112 | 239.880 median by distance | Model | [file](../../artifacts/gps_travel_time/evaluation_tt064_test.json) |

### RQ4 · Calibration of the SR-87 simulation (Hesara)

Label `simulated`, compared with `observed` counts of 10 to 14 June 2019. MAE in vehicles per hour and station. The baseline is the
simulation without calibration.

| Stations | Calibrated MAE | Baseline MAE | Better | Evidence |
|---|---:|---:|---|---|
| Ten fitting stations | 635.99 | 860.95 | Calibrated, 26.1% | [result](../../artifacts/calibration/calibration-result.json) |
| Station 400654, never used for fitting | 615.10 | 698.00 | Calibrated | [details](../../artifacts/calibration/holdout-analysis.json) |
| Two stations with a lane mismatch | 1161.13 | 807.55 | **Baseline** | [report](../research/RQ4_CALIBRATION.md) |

## 4. What we must say next to each result

| Result | Always say |
|---|---|
| All | Recorded data is never called live. Results from different places are never combined or compared as one network |
| RQ1 | On v1 the simple baseline wins on all three targets. The v1 model overestimates the effect of a closure on journey time by about 17 s |
| RQ1 | On v2 at high demand with the road closed, the models underestimate this effect by about 75 s. The speed gain there is not certain, because its interval includes zero |
| RQ1 | On v2 at high demand with the road **open**, piecewise interpolation is better than the models for delay (8.71 against 10.05 s) and journey time (9.44 against 10.75 s) |
| RQ1 | The network is simulated. The results say nothing about real roads |
| RQ2 | The two splits overlap, so they are not two independent confirmations |
| RQ2 | Errors are much larger in the morning peak. At 60 minutes on 70/15/15 the MAE is 11.22 km/h in the peak and 2.27 km/h outside it |
| RQ2 | At sensor 404452 the "same time last week" baseline has no error at all and beats the model. The cause is not known |
| RQ3 | Training, validation and test come from the same clip. The result is not proof for another road, camera or weather |
| RQ3 | An AI assistant corrected 112 of the 139 labelled frames, and no person has reviewed 101 of them |
| RQ3 | The total count of 155 against 155 is partly luck |
| RQ5 | The data licence is CC BY-NC 4.0, so only noncommercial use is allowed |
| RQ5 | The test has 61 days with Thanksgiving and Christmas, and the repeated autumn hour is not resolved. The confidence intervals are exploratory |
| RQ6 | The user must give the destination. For trips of 5 km or more the MAE is 337.97 s, and R² is negative in all three length groups |
| RQ4 | The errors are still large: the mean GEH, a common measure for traffic counts, fell only from 15.04 to 11.07 |
| RQ4 | Calibration made stations 400178 and 404452 worse. Our map has three lanes there, and the sensors report two |
| RQ4 | It covers only four rush hours on five weekdays. The simulation starts empty and has no traffic from ramps. The data licence is CC BY-NC 4.0 |
| SR-87 closures | The demand is synthetic. The closure page does not use the calibrated settings |

## 5. Open points

| No. | Point | Owner |
|---|---|---|
| 1 | Done: the RQ1 model card names the v2 cases where piecewise interpolation wins ([72](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/72)) | Lasal |
| 2 | Done: the RQ2 model card is on the About page ([74](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/74)) | Pasindu |
| 3 | Done: the speed forecast was tested with the real RQ2 files and its time was measured (TT-096) | Yasith, Gayashan |
| 4 | Done: the README shows the finished pages and the final design ([71](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/71), [77](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/77), [84](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/84)) | Gayashan |
| 5 | Partly done: the search for secrets found no leaks on `main` at `43e022e` (NFR-4). On 2 January 2027 Pasindu ran it on `main` at `3d60886` and on the history of all branches, also with no leaks. The result for the final release commit is in the notes of release v1.0.0 | Pasindu |
| 6 | Done: the pale buttons ([80](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/80)) and the chart label are fixed, and the final design was checked ([record](ACCESSIBILITY.md)) | Pasindu |
| 7 | Done: all finished pages are added, and the integration review tested them together (TT-096) | Gayashan |
| 8 | Done: the numbers in the report and slides match section 3, and the report names the limits of section 4. The slides name the main ones. Check again if they change | Gayashan |
| 9 | Done: the two dashboard cards show source, period and label ([79](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/79)) | Pasindu |
| 10 | Sample rows: only the synthetic dataset shows them. We keep this as a limit unless Yasith decides something else | Yasith |

## 6. Review

| Role | Member | Date | Result |
|---|---|---|---|
| Owner | Gayashan | 1 January 2027 | Read the first draft (`160666d`) and compared five main numbers, one per experiment, with their result files. All match. On 2 January 2027, Gayashan also read the final version |
| Reviewer | Pasindu (in place of Lasal) | 2 January 2027 | Reviewed the claims, the result table, the limits and the open checks, and approved them in [70](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/70) |
