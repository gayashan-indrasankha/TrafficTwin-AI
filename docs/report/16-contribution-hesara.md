# 16. Contribution of Hesara

Reviewed by Hesara.

## My work

I was responsible for the sensor and flow work on SR-87. I worked with Codex on the shared data contracts, the LargeST manifest and station list, and the pipeline that prepares the sensor readings. My RQ5 work covered the recorded flow patterns, three forecasting baselines and the models that predict counts at three horizons. For RQ4, I used Lasal's corridor network and simulator hooks to fit hourly demand and report the held-out results, including the stations where the original simulation did better.

I also contributed the Sensors, Flow Forecast and Calibration pages, the first connection between a scenario page and a SUMO job, and Docker work that made it possible to start and check the application together.

## How I worked with the others

Yasith reviewed the RQ5 protocol, and I reused the feature and evaluation code he developed for the speed work. I reviewed his final RQ2 pull request using the saved results. I reviewed Lasal's calibration protocol and discussed the bypass share and warm-up with him. Gayashan reviewed my calibration and forecast work, and tested the Docker setup on a second computer.

## How I used AI, and how I checked it

I used Codex to draft code, tests and documentation, to check saved results and to prepare these report sections. I signed off on my sensor, flow, calibration, job and dataset contracts in PR #6. I also manually reviewed the updated PR #60 before approving it. During that review, Codex reproduced a case where CCTV startup cleanup could delete an unrelated completed replay. Gayashan changed the cleanup to match full job IDs and leave legacy folders alone. The automated test evidence and my review decision are separate records.

## What I can explain

I can explain how we split the SR-87 flow data by time, chose models and baselines on validation, and used the test period once at the end. I can also explain how we calibrated SUMO and why the overall error fell even though two stations with a lane mismatch got worse.

## Records on GitHub, 1 January 2027

This list helps you to remember. The person who opened a pull request did not always do all of the work in it. Say so where it is true.

**Opened and merged (15):**

- [6](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/6) TT-011/TA-18-Shared-JSON-schemas-fixtures-and-tests
- [7](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/7) TT-004 (TA-13) Record collector shutdown and partial archives
- [8](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/8) TT-005 (TA-14) Add verified LargeST 2019 dataset manifest
- [18](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/18) TT-005 TA-14: Document the 11 LargeST SR-87 northbound stations
- [19](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/19) TT-040 TA-33: Ingest SR-87 observations and report station coverage
- [20](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/20) TT-040 TA-33: Verify LargeST clock timing and PEMS-BAY zero speeds
- [25](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/25) TT-005 TA-14: Close H3 and reconcile Hesara review evidence
- [26](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/26) TT-094 TA-63: Start web and API together and document security checks
- [28](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/28) TT-041: SR-87 flow analysis and validation baselines (RQ5)
- [38](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/38) TT-042: SR-87 flow forecasts and held-out RQ5 evaluation
- [39](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/39) TT-090: run six-node SUMO jobs from the Scenario page
- [54](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/54) TA-70 Fix SUMO startup in the Docker API image
- [55](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/55) TA-74 Build and test the Docker stack in CI
- [68](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/68) TT-044 (TA-48): Sensor observations, flow forecasting, and SR-87 calibration
- [73](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/73) TT-043 (TA-47): Fit and evaluate SR-87 hourly calibration

**Reviews or approvals recorded on merged pull requests (14):** [9](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/9), [10](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/10), [15](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/15), [22](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/22), [41](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/41), [43](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/43), [44](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/44), [45](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/45), [51](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/51), [52](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/52), [56](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/56), [60](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/60), [63](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/63), [69](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/69).

**Other work recorded in the repository:**

- Labelled 34 frames and checked the 27 frames of Pasindu
- Counted the vehicles of the test section, like Yasith
