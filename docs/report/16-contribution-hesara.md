# 16. Contribution of Hesara

First draft by Gayashan with Claude Code, from the project records. Hesara reads and corrects it: TO CONFIRM.

## Work of Hesara

**Flow forecasting (RQ5) and calibration (RQ4).** Hesara was responsible for both experiments, from the data to the test and the report. This
includes the Sensors, Flow and Calibration views of the application.

**Data and contracts.** Hesara was responsible for the shared JSON formats, the description of the LargeST data and the code that reads the sensor data.

**Running the system.** Hesara was responsible for starting the website and the API together in Docker, the security checks and the Docker check on GitHub.
Hesara also connected the first SUMO jobs to the Scenario page.

## Work with the others

Gayashan and Pasindu reviewed the pull requests. Hesara reviewed or approved 14 merged pull requests, most of them from Gayashan, and reviewed the RQ2
experiment of Yasith. In the review of PR 60, Hesara found a problem with the deletion of old video files, and it was fixed before the
merge. Hesara counted the vehicles of the test section for RQ3 separately from Yasith. Hesara also labelled 34 frames and
checked the 27 frames of Pasindu.

## Use of AI, and checks

Hesara used Codex. The AI log has 20 rows for this work. Codex helped with the data code, the training, the calibration, the tests, the Docker
setup and the pages.

Some results have a second check in the log. For example, Gayashan repeated the sensor calculations on made-up data with other code, and an independent
calculation matched 432 baseline scores. In 8 rows, a human check is still open or partly open.

## What Hesara can explain

_Name the parts that you can explain without help, for example a model, a page or a test. Only Hesara can write this part._

_Write here._

## Records on GitHub, 1 January 2027

The person who opened a pull request did not always do all of the work in it.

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
