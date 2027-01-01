# 16. Contribution of Yasith

First draft by Gayashan with Claude Code, from the project records. Yasith read it and confirmed on 1 January 2027 that it is true.

## Work of Yasith

**Speed forecasting (RQ2).** Yasith was responsible for this experiment: the data split, the analysis of the training data, the baselines, the
trained models, the test on two splits and the model card. Yasith was also responsible for the speed forecast in the API and on the Forecasting page.

**Shared ML rules.** Yasith was responsible for the first version of the ML protocol and for the evaluation code that other experiments also use.

**Pages.** Yasith was responsible for the Model Evaluation page and the Dataset Explorer page.

## Work with the others

Gayashan reviewed all nine pull requests, and Hesara reviewed the RQ2 experiment. Yasith reviewed the protocol of RQ5. Yasith counted the vehicles of the test
section for RQ3 separately from Hesara, and they settled the differences together. Yasith also labelled 31 frames and checked the 34 frames
of Hesara.

## Use of AI, and checks

Yasith used Codex. The AI log has 34 rows for this work. Codex helped with the data preparation, the features, the training, the tests, the
documents and the pages. The rows describe small steps, and each step has automatic checks.

Yasith developed this work with AI help and reviewed the code and the accuracy of the results (Yasith's statement, 1 January 2027). The single
rows of the log do not name these checks.

## What Yasith can explain

I can explain how we prepared the speed data, created time-based splits and built features without future-data leakage. I can also explain
model selection, comparison with persistence and last-week baselines, and limitations such as overlapping splits and larger peak-hour errors.

## Records on GitHub, 1 January 2027

The person who opened a pull request did not always do all of the work in it.

**Opened and merged (9):**

- [17](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/17) TT-012: Build the ML protocol template and shared evaluation module
- [29](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/29) TT-030: Prepare PEMS-BAY corridor data and chronological splits
- [31](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/31) TT-031: Training-only speed EDA and RQ2 protocol findings
- [32](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/32) TT-032 (TA-32): Speed features and validation baselines
- [40](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/40) TT-033 (TA-44): Train and tune direct RF/GBM speed models
- [58](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/58) TT-035: Speed forecasting API and replay page
- [63](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/63) TT-034: RQ2 test evaluation on both splits and model card
- [67](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/67) TT-036: Model Evaluation page and saved-artifact API
- [76](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/76) TT-092: Dataset Explorer page and manifest API

**Reviews or approvals recorded on merged pull requests (0):** none.

**Other work recorded in the repository:**

- Labelled 31 frames and checked the 34 frames of Hesara
- Counted the vehicles of the test section, like Hesara
